"""Runs the whole pipeline for one uploaded file: bronze -> silver -> validate -> gold."""

import hashlib
from collections import Counter
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import cast

import pandas as pd
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Dataset, IngestionRun, RejectedRecord, SalesTransaction
from app.pipeline.errors import DuplicateUploadError, PipelineInputError
from app.pipeline.quality import quality_score
from app.pipeline.silver import read_table, to_silver
from app.pipeline.validation import find_invalid_rows

ALLOWED_SUFFIXES = {".csv", ".xlsx"}
DEDUPE_KEY = ["order_id", "order_date", "product", "quantity", "unit_price"]
CHUNK = 5_000


def _cents(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _bronze_save(content: bytes, sha256: str, suffix: str, org_id: int, settings: Settings) -> Path:
    folder = Path(settings.bronze_dir) / f"org_{org_id}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{sha256}{suffix}"
    path.write_bytes(content)
    return path


def run_pipeline(
    db: Session,
    organization_id: int,
    filename: str,
    content: bytes,
    settings: Settings,
    today: date | None = None,
) -> IngestionRun:
    today = today or datetime.now(UTC).date()
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise PipelineInputError("Only .csv and .xlsx files are supported.")
    if not content:
        raise PipelineInputError("The file is empty.")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise PipelineInputError(f"The file is larger than {settings.max_upload_mb} MB.")

    sha256 = hashlib.sha256(content).hexdigest()
    existing = db.scalar(
        select(Dataset).where(Dataset.organization_id == organization_id, Dataset.sha256 == sha256)
    )
    if existing is not None:
        last_run = db.scalar(
            select(IngestionRun.id)
            .where(IngestionRun.dataset_id == existing.id)
            .order_by(IngestionRun.id.desc())
        )
        raise DuplicateUploadError(existing.id, last_run)

    # Bronze: keep the original bytes exactly as received.
    path = _bronze_save(content, sha256, suffix, organization_id, settings)
    dataset = Dataset(
        organization_id=organization_id,
        original_filename=Path(filename).name[:255],
        sha256=sha256,
        size_bytes=len(content),
        stored_path=str(path),
    )
    db.add(dataset)
    db.flush()

    run = IngestionRun(organization_id=organization_id, dataset_id=dataset.id, status="running")
    db.add(run)
    db.flush()

    try:
        _process(db, run, path, settings, today)
    except PipelineInputError as exc:
        run.status = "failed"
        run.error_message = str(exc)[:1000]
        run.finished_at = datetime.now(UTC)
        db.commit()
        raise
    db.commit()
    db.refresh(run)
    return run


def _process(db: Session, run: IngestionRun, path: Path, settings: Settings, today: date) -> None:
    raw = read_table(path)
    if len(raw) > settings.max_rows:
        raise PipelineInputError(f"The file has more than {settings.max_rows:,} rows.")
    if raw.empty:
        raise PipelineInputError("The file has a header but no data rows.")

    # Silver: standardized names and types, every row kept.
    typed, blank, mapping = to_silver(raw)

    # Validate with the Pandera schema; each invalid row gets one reason.
    invalid = find_invalid_rows(typed, blank, today)
    valid = typed.drop(index=list(invalid))

    # Duplicates: identical order line seen earlier in the file (the first one is kept).
    is_duplicate = valid.duplicated(subset=DEDUPE_KEY, keep="first")
    first_seen = valid[~is_duplicate]

    # Overlapping files: lines already loaded from an earlier upload are not loaded twice.
    already_loaded = _already_loaded(db, run.organization_id, first_seen)
    clean = first_seen.drop(index=list(already_loaded))

    reason_counts = Counter(invalid.values())
    if is_duplicate.any():
        reason_counts["duplicate"] = int(is_duplicate.sum())
    if already_loaded:
        reason_counts["already_loaded"] = len(already_loaded)
    removed_duplicates = int(is_duplicate.sum()) + len(already_loaded)

    # Every removed row is kept with its reason: invalid rows and duplicate copies alike.
    removed = {
        **invalid,
        **{int(i): "duplicate" for i in valid.index[is_duplicate]},
        **{i: "already_loaded" for i in already_loaded},
    }
    for index, reason in sorted(removed.items()):
        db.add(
            RejectedRecord(
                organization_id=run.organization_id,
                run_id=run.id,
                row_number=int(index) + 2,  # +1 for the header line, +1 for 1-based numbering
                reason=reason,
                raw_data={str(k): str(v) for k, v in raw.loc[index].items()},
            )
        )

    # Gold: validated sales lines, each pointing back at its row in the original file.
    gold_rows = [_gold_row(run, cast(int, index), row) for index, row in clean.iterrows()]
    for start in range(0, len(gold_rows), CHUNK):
        db.execute(insert(SalesTransaction), gold_rows[start : start + CHUNK])

    run.rows_in = len(raw)
    run.duplicates_removed = removed_duplicates
    run.rows_rejected = len(invalid)
    run.rows_clean = len(clean)
    run.quality_score = quality_score(run.rows_in, run.rows_clean)
    run.reason_counts = dict(reason_counts)
    run.column_mapping = mapping
    run.status = "succeeded"
    run.finished_at = datetime.now(UTC)


def _line_key(
    order_id: object, day: date, product: object, quantity: object, unit_price: object
) -> tuple[str, date, str, Decimal, Decimal]:
    return (
        str(order_id),
        day,
        str(product),
        Decimal(str(quantity)).quantize(Decimal("0.001")),
        _cents(Decimal(str(unit_price))),
    )


def _already_loaded(db: Session, organization_id: int, rows: pd.DataFrame) -> list[int]:
    """Row indexes whose order line already exists in this organization's gold table."""
    if rows.empty:
        return []
    days = rows["order_date"].dt.date
    existing = {
        _line_key(r.order_id, r.order_date, r.product, r.quantity, r.unit_price)
        for r in db.execute(
            select(
                SalesTransaction.order_id,
                SalesTransaction.order_date,
                SalesTransaction.product,
                SalesTransaction.quantity,
                SalesTransaction.unit_price,
            ).where(
                SalesTransaction.organization_id == organization_id,
                SalesTransaction.order_date >= days.min(),
                SalesTransaction.order_date <= days.max(),
            )
        )
    }
    if not existing:
        return []
    return [
        cast(int, index)
        for index, row in rows.iterrows()
        if _line_key(
            row["order_id"],
            row["order_date"].date(),
            row["product"],
            row["quantity"],
            row["unit_price"],
        )
        in existing
    ]


def _gold_row(run: IngestionRun, index: int, row: pd.Series) -> dict[str, object]:
    quantity = Decimal(str(row["quantity"]))
    unit_price = Decimal(str(row["unit_price"]))
    return {
        "organization_id": run.organization_id,
        "run_id": run.id,
        "order_id": row["order_id"],
        "order_date": row["order_date"].date(),
        "product": row["product"],
        "category": row["category"] if isinstance(row["category"], str) else None,
        "quantity": quantity,
        "unit_price": _cents(unit_price),
        "line_total": _cents(quantity * unit_price),
        "source_row": int(index) + 2,
    }

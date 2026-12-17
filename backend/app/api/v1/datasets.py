"""Upload files, run the pipeline, and read back what it found."""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models import IngestionRun, Organization, RejectedRecord
from app.pipeline.errors import DuplicateUploadError, PipelineInputError
from app.pipeline.runner import run_pipeline
from app.schemas.datasets import RejectedOut, RejectedPage, RunOut
from app.services.organizations import get_current_organization

router = APIRouter(tags=["datasets"])

DEMO_FILE = Path(__file__).resolve().parents[2] / "sample_data" / "demo_shop_sales.csv"

Db = Annotated[Session, Depends(get_db)]
Org = Annotated[Organization, Depends(get_current_organization)]
Config = Annotated[Settings, Depends(get_settings)]


def _run_out(run: IngestionRun) -> RunOut:
    return RunOut(
        id=run.id,
        dataset_id=run.dataset_id,
        filename=run.dataset.original_filename,
        status=run.status,
        started_at=run.started_at,
        finished_at=run.finished_at,
        rows_in=run.rows_in,
        duplicates_removed=run.duplicates_removed,
        rows_rejected=run.rows_rejected,
        rows_clean=run.rows_clean,
        quality_score=run.quality_score,
        reason_counts=run.reason_counts,
        column_mapping=run.column_mapping,
        error_message=run.error_message,
    )


def _get_run(db: Session, org: Organization, run_id: int) -> IngestionRun:
    run = db.scalar(
        select(IngestionRun).where(
            IngestionRun.id == run_id, IngestionRun.organization_id == org.id
        )
    )
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Run not found.")
    return run


def _process(
    db: Session, org: Organization, settings: Settings, name: str, content: bytes
) -> RunOut:
    try:
        return _run_out(run_pipeline(db, org.id, name, content, settings))
    except PipelineInputError as exc:
        raise HTTPException(422, str(exc)) from exc
    except DuplicateUploadError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail={"message": str(exc), "run_id": exc.run_id, "dataset_id": exc.dataset_id},
        ) from exc


@router.post("/datasets/upload", response_model=RunOut, status_code=status.HTTP_201_CREATED)
async def upload_dataset(file: UploadFile, db: Db, org: Org, settings: Config) -> RunOut:
    limit = settings.max_upload_mb * 1024 * 1024
    content = await file.read(limit + 1)  # never read more than the limit into memory
    if len(content) > limit:
        raise HTTPException(
            413,
            f"The file is larger than {settings.max_upload_mb} MB.",
        )
    return _process(db, org, settings, file.filename or "upload", content)


@router.post("/datasets/demo", response_model=RunOut)
def load_demo_dataset(response: Response, db: Db, org: Org, settings: Config) -> RunOut:
    """Load the built-in sample shop. Safe to call again: it returns the existing run."""
    try:
        run = run_pipeline(db, org.id, DEMO_FILE.name, DEMO_FILE.read_bytes(), settings)
    except DuplicateUploadError as exc:
        if exc.run_id is None:
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
        return _run_out(_get_run(db, org, exc.run_id))
    response.status_code = status.HTTP_201_CREATED
    return _run_out(run)


@router.get("/runs", response_model=list[RunOut])
def list_runs(db: Db, org: Org, limit: Annotated[int, Query(ge=1, le=100)] = 20) -> list[RunOut]:
    runs = db.scalars(
        select(IngestionRun)
        .where(IngestionRun.organization_id == org.id)
        .order_by(IngestionRun.id.desc())
        .limit(limit)
    ).all()
    return [_run_out(run) for run in runs]


@router.get("/runs/{run_id}", response_model=RunOut)
def get_run(run_id: int, db: Db, org: Org) -> RunOut:
    return _run_out(_get_run(db, org, run_id))


@router.get("/runs/{run_id}/removed", response_model=RejectedPage)
def list_removed(
    run_id: int,
    db: Db,
    org: Org,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    reason: str | None = None,
) -> RejectedPage:
    """Rows taken out of the data by this run: rejected rows and duplicate copies."""
    _get_run(db, org, run_id)
    conditions = [RejectedRecord.run_id == run_id, RejectedRecord.organization_id == org.id]
    if reason:
        conditions.append(RejectedRecord.reason == reason)
    total = db.scalar(select(func.count()).select_from(RejectedRecord).where(*conditions)) or 0
    rows = db.scalars(
        select(RejectedRecord)
        .where(*conditions)
        .order_by(RejectedRecord.row_number)
        .limit(limit)
        .offset(offset)
    ).all()
    return RejectedPage(total=total, items=[RejectedOut.model_validate(r) for r in rows])

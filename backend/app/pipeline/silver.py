"""Silver layer: read the raw file and standardize types, without dropping any row."""

from pathlib import Path

import pandas as pd

from app.pipeline.columns import OPTIONAL, REQUIRED, map_columns
from app.pipeline.errors import PipelineInputError


def read_table(path: Path) -> pd.DataFrame:
    """Read every cell as text so nothing is silently converted."""
    try:
        if path.suffix.lower() == ".csv":
            try:
                return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
            except UnicodeDecodeError:
                return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="cp1252")
        return pd.read_excel(path, dtype=str, keep_default_na=False, engine="openpyxl")
    except Exception as exc:
        raise PipelineInputError(
            "Could not read this file. Please upload a valid .csv or .xlsx export."
        ) from exc


def _text(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip()


def parse_dates(series: pd.Series) -> pd.Series:
    """ISO dates first (also Excel's '2026-03-05 00:00:00'), then Indian day-first dates."""
    text = _text(series)
    blank = text.isna() | (text == "")
    text = text.mask(blank)
    parsed = pd.to_datetime(text, format="ISO8601", errors="coerce")
    retry = parsed.isna() & ~blank
    if retry.any():
        fallback = pd.to_datetime(text.where(retry), format="mixed", dayfirst=True, errors="coerce")
        parsed = parsed.fillna(fallback)
    return parsed.astype("datetime64[ns]")


def parse_number(series: pd.Series) -> pd.Series:
    """Numbers like '1,299', '₹540' or 'Rs. 40' become floats; anything else becomes NaN."""
    text = _text(series)
    cleaned = text.str.replace(r"(?i)rs\.?|inr|₹|,|\s", "", regex=True)
    numbers = pd.to_numeric(cleaned.mask(cleaned == ""), errors="coerce")
    return numbers.astype("float64")


def to_silver(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str]]:
    """Return (typed frame, blank-cell flags, column mapping) with the raw row index kept."""
    mapping = map_columns([str(c) for c in raw.columns])
    picked = {name: raw[mapping[name]] for name in REQUIRED + OPTIONAL if name in mapping}

    blank = pd.DataFrame({name: _text(col).fillna("") == "" for name, col in picked.items()})

    def clean_text(col: pd.Series) -> pd.Series:
        return _text(col).replace("", pd.NA).astype("object").where(lambda s: s.notna(), None)

    typed = pd.DataFrame(
        {
            "order_id": clean_text(picked["order_id"]),
            "order_date": parse_dates(picked["order_date"]),
            "product": clean_text(picked["product"]),
            "category": clean_text(picked["category"])
            if "category" in picked
            else pd.Series([None] * len(raw), index=raw.index, dtype="object"),
            "quantity": parse_number(picked["quantity"]),
            "unit_price": parse_number(picked["unit_price"]),
        },
        index=raw.index,
    )
    return typed, blank, mapping

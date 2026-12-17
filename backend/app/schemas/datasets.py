from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    filename: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    rows_in: int
    duplicates_removed: int
    rows_rejected: int
    rows_clean: int
    quality_score: float | None
    reason_counts: dict[str, int]
    column_mapping: dict[str, str]
    error_message: str | None


class RejectedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row_number: int
    reason: str
    raw_data: dict[str, Any]


class RejectedPage(BaseModel):
    total: int
    items: list[RejectedOut]

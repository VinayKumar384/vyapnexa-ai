from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.organization import utcnow


class Dataset(Base):
    """One uploaded file (the bronze layer keeps the original bytes on disk)."""

    __tablename__ = "datasets"
    __table_args__ = (UniqueConstraint("organization_id", "sha256", name="uq_dataset_org_sha256"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    stored_path: Mapped[str] = mapped_column(String(500))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    runs: Mapped[list["IngestionRun"]] = relationship(back_populates="dataset")


class IngestionRun(Base):
    """One execution of the pipeline on a dataset, with every row accounted for."""

    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id"), index=True)
    status: Mapped[str] = mapped_column(String(20))  # running | succeeded | failed
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rows_in: Mapped[int] = mapped_column(Integer, default=0)
    duplicates_removed: Mapped[int] = mapped_column(Integer, default=0)
    rows_rejected: Mapped[int] = mapped_column(Integer, default=0)
    rows_clean: Mapped[int] = mapped_column(Integer, default=0)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    # {"invalid_date": 15, ...} and {"order_id": "Invoice No", ...}
    reason_counts: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    column_mapping: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    error_message: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    dataset: Mapped[Dataset] = relationship(back_populates="runs")


class RejectedRecord(Base):
    """A row that failed validation, with the rule it broke and its original values."""

    __tablename__ = "rejected_records"
    __table_args__ = (Index("ix_rejected_run_row", "run_id", "row_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("ingestion_runs.id"))
    row_number: Mapped[int] = mapped_column(Integer)  # line number in the original file
    reason: Mapped[str] = mapped_column(String(50))
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSON)

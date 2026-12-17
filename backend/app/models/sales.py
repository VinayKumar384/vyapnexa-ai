from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class SalesTransaction(Base):
    """Gold layer: one validated sales line. Dashboards and AI tools read only this."""

    __tablename__ = "sales_transactions"
    __table_args__ = (Index("ix_sales_org_date", "organization_id", "order_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    run_id: Mapped[int] = mapped_column(ForeignKey("ingestion_runs.id"), index=True)
    order_id: Mapped[str] = mapped_column(String(100))
    order_date: Mapped[date] = mapped_column(Date)
    product: Mapped[str] = mapped_column(String(300))
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    line_total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    source_row: Mapped[int] = mapped_column(Integer)  # lineage: row number in the original file

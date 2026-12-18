"""KPI queries over the gold layer (sales_transactions).

Rules that keep the numbers trustworthy:
- everything is filtered by organization_id (and optionally an inclusive date range);
- money is summed in the database as exact decimals and rounded only for display;
- the same definitions are used by the dashboard and (later) the AI assistant's tools.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import ColumnElement, distinct, func, select
from sqlalchemy.orm import Session

from app.models import Dataset, IngestionRun, SalesTransaction

T = SalesTransaction
CENT = Decimal("0.01")

DEFINITIONS: dict[str, dict[str, str]] = {
    "revenue": {
        "label": "Revenue",
        "definition": "Sum of quantity x unit price for every validated sales line in the period.",
        "formula": "SUM(line_total)",
    },
    "orders": {
        "label": "Orders",
        "definition": "Number of different order IDs in the period.",
        "formula": "COUNT(DISTINCT order_id)",
    },
    "units": {
        "label": "Units sold",
        "definition": "Total quantity sold across validated sales lines.",
        "formula": "SUM(quantity)",
    },
    "aov": {
        "label": "Average order value",
        "definition": "Revenue divided by the number of orders.",
        "formula": "SUM(line_total) / COUNT(DISTINCT order_id)",
    },
}


@dataclass(frozen=True)
class Kpis:
    revenue: Decimal
    orders: int
    units: Decimal
    lines: int

    @property
    def aov(self) -> Decimal | None:
        if self.orders == 0:
            return None
        return money(self.revenue / self.orders)


@dataclass(frozen=True)
class ProductRow:
    product: str
    revenue: Decimal
    units: Decimal
    orders: int


@dataclass(frozen=True)
class CategoryRow:
    category: str
    revenue: Decimal
    units: Decimal


@dataclass(frozen=True)
class DayRow:
    day: date
    revenue: Decimal
    orders: int


def money(value: Decimal | float | int | None) -> Decimal:
    return Decimal(str(value or 0)).quantize(CENT, rounding=ROUND_HALF_UP)


def _conditions(org_id: int, start: date | None, end: date | None) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = [T.organization_id == org_id]
    if start is not None:
        conditions.append(T.order_date >= start)
    if end is not None:
        conditions.append(T.order_date <= end)
    return conditions


def data_bounds(db: Session, org_id: int) -> tuple[date, date] | None:
    low, high = db.execute(
        select(func.min(T.order_date), func.max(T.order_date)).where(T.organization_id == org_id)
    ).one()
    if low is None or high is None:
        return None
    return _as_date(low), _as_date(high)


def _as_date(value: object) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def kpis(db: Session, org_id: int, start: date | None, end: date | None) -> Kpis:
    revenue, orders, units, lines = db.execute(
        select(
            func.coalesce(func.sum(T.line_total), 0),
            func.count(distinct(T.order_id)),
            func.coalesce(func.sum(T.quantity), 0),
            func.count(T.id),
        ).where(*_conditions(org_id, start, end))
    ).one()
    return Kpis(
        revenue=money(revenue),
        orders=int(orders),
        units=Decimal(str(units)).quantize(Decimal("0.001")).normalize(),
        lines=int(lines),
    )


def previous_period(start: date, end: date) -> tuple[date, date]:
    """The period of the same length that ends the day before `start`."""
    days = (end - start).days + 1
    return start - timedelta(days=days), start - timedelta(days=1)


def daily_trend(db: Session, org_id: int, start: date | None, end: date | None) -> list[DayRow]:
    rows = db.execute(
        select(T.order_date, func.sum(T.line_total), func.count(distinct(T.order_id)))
        .where(*_conditions(org_id, start, end))
        .group_by(T.order_date)
        .order_by(T.order_date)
    ).all()
    return [DayRow(_as_date(day), money(rev), int(orders)) for day, rev, orders in rows]


def top_products(
    db: Session, org_id: int, start: date | None, end: date | None, limit: int = 10
) -> list[ProductRow]:
    revenue = func.sum(T.line_total)
    rows = db.execute(
        select(T.product, revenue, func.sum(T.quantity), func.count(distinct(T.order_id)))
        .where(*_conditions(org_id, start, end))
        .group_by(T.product)
        .order_by(revenue.desc(), T.product)
        .limit(limit)
    ).all()
    return [
        ProductRow(name, money(rev), Decimal(str(units)).normalize(), int(orders))
        for name, rev, units, orders in rows
    ]


def categories(db: Session, org_id: int, start: date | None, end: date | None) -> list[CategoryRow]:
    label = func.coalesce(T.category, "Uncategorized")
    revenue = func.sum(T.line_total)
    rows = db.execute(
        select(label, revenue, func.sum(T.quantity))
        .where(*_conditions(org_id, start, end))
        .group_by(label)
        .order_by(revenue.desc(), label)
    ).all()
    return [
        CategoryRow(name, money(rev), Decimal(str(units)).normalize()) for name, rev, units in rows
    ]


def evidence_rows(
    db: Session, org_id: int, start: date | None, end: date | None
) -> list[tuple[SalesTransaction, str]]:
    """Every sales line in the period with the name of the file it came from."""
    result = db.execute(
        select(T, Dataset.original_filename)
        .join(IngestionRun, IngestionRun.id == T.run_id)
        .join(Dataset, Dataset.id == IngestionRun.dataset_id)
        .where(*_conditions(org_id, start, end))
        .order_by(T.line_total.desc(), T.id)
    )
    return [(row[0], str(row[1])) for row in result]

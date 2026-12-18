"""Dashboard numbers and the 'show your work' evidence behind each of them."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.metrics import queries as q
from app.models import Organization
from app.schemas.metrics import (
    CategoryOut,
    EvidenceLine,
    EvidenceOut,
    KpiOut,
    OverviewOut,
    ProductOut,
    RangeOut,
    TrendPoint,
)
from app.services.organizations import get_current_organization

router = APIRouter(prefix="/metrics", tags=["metrics"])

Db = Annotated[Session, Depends(get_db)]
Org = Annotated[Organization, Depends(get_current_organization)]
Start = Annotated[date | None, Query()]
End = Annotated[date | None, Query()]


def _resolve_range(
    db: Session, org: Organization, start: date | None, end: date | None
) -> tuple[date, date, date, date] | None:
    bounds = q.data_bounds(db, org.id)
    if bounds is None:
        return None
    low, high = bounds
    start = max(start or low, low)
    end = min(end or high, high)
    if start > end:
        raise HTTPException(422, "The start date must not be after the end date.")
    return low, high, start, end


def _pct_change(current: Decimal | int | None, previous: Decimal | int | None) -> float | None:
    if current is None or previous is None or previous == 0:
        return None
    return round(float((Decimal(current) - Decimal(previous)) / Decimal(previous) * 100), 1)


def _num(value: Decimal | int | None) -> float | None:
    return None if value is None else float(value)


def _kpi(key: str, now: q.Kpis, before: q.Kpis, show_prev: bool) -> KpiOut:
    values: dict[str, tuple[Decimal | int | None, Decimal | int | None]] = {
        "revenue": (now.revenue, before.revenue),
        "orders": (now.orders, before.orders),
        "units": (now.units, before.units),
        "aov": (now.aov, before.aov),
    }
    current, previous = values[key]
    if not show_prev:
        previous = None
    return KpiOut(
        key=key,
        label=q.DEFINITIONS[key]["label"],
        value=_num(current),
        previous=_num(previous),
        change_pct=_pct_change(current, previous),
    )


@router.get("/overview", response_model=OverviewOut)
def overview(db: Db, org: Org, start: Start = None, end: End = None) -> OverviewOut:
    resolved = _resolve_range(db, org, start, end)
    if resolved is None:
        return OverviewOut(
            has_data=False, range=None, kpis=[], trend=[], top_products=[], categories=[]
        )
    low, high, start, end = resolved
    prev_start, prev_end = q.previous_period(start, end)
    now = q.kpis(db, org.id, start, end)
    before = q.kpis(db, org.id, prev_start, prev_end)
    show_prev = before.lines > 0

    total = now.revenue or Decimal(1)
    return OverviewOut(
        has_data=True,
        range=RangeOut(
            available_start=low,
            available_end=high,
            start=start,
            end=end,
            previous_start=prev_start,
            previous_end=prev_end,
        ),
        kpis=[_kpi(key, now, before, show_prev) for key in ("revenue", "orders", "aov", "units")],
        trend=[
            TrendPoint(date=d.day, revenue=float(d.revenue), orders=d.orders)
            for d in q.daily_trend(db, org.id, start, end)
        ],
        top_products=[
            ProductOut(
                product=p.product,
                revenue=float(p.revenue),
                units=float(p.units),
                orders=p.orders,
                share_pct=round(float(p.revenue / total * 100), 1),
            )
            for p in q.top_products(db, org.id, start, end)
        ],
        categories=[
            CategoryOut(
                category=c.category,
                revenue=float(c.revenue),
                units=float(c.units),
                share_pct=round(float(c.revenue / total * 100), 1),
            )
            for c in q.categories(db, org.id, start, end)
        ],
    )


def _recompute(metric: str, lines: list[tuple[str, Decimal, Decimal]]) -> Decimal | None:
    """Recompute a metric from raw rows in plain Python, independent of the SQL."""
    if metric == "revenue":
        return q.money(sum((total for _, _, total in lines), Decimal(0)))
    if metric == "units":
        return sum((qty for _, qty, _ in lines), Decimal(0))
    orders = {order_id for order_id, _, _ in lines}
    if metric == "orders":
        return Decimal(len(orders))
    if not orders:
        return None
    revenue = sum((total for _, _, total in lines), Decimal(0))
    return q.money(revenue / len(orders))


@router.get("/evidence", response_model=EvidenceOut)
def evidence(
    db: Db,
    org: Org,
    metric: Annotated[str, Query()],
    start: Start = None,
    end: End = None,
) -> EvidenceOut:
    if metric not in q.DEFINITIONS:
        raise HTTPException(404, f"Unknown metric. Choose one of: {', '.join(q.DEFINITIONS)}.")
    resolved = _resolve_range(db, org, start, end)
    if resolved is None:
        raise HTTPException(404, "No data yet. Upload a sales file first.")
    _, _, start, end = resolved

    now = q.kpis(db, org.id, start, end)
    shown_values: dict[str, Decimal | int | None] = {
        "revenue": now.revenue,
        "orders": now.orders,
        "units": now.units,
        "aov": now.aov,
    }
    shown = shown_values[metric]

    all_rows = q.evidence_rows(db, org.id, start, end)
    recomputed = _recompute(
        metric,
        [
            (row.order_id, Decimal(str(row.quantity)), Decimal(str(row.line_total)))
            for row, _ in all_rows
        ],
    )
    verified = recomputed is not None and shown is not None and Decimal(str(shown)) == recomputed

    meta = q.DEFINITIONS[metric]
    return EvidenceOut(
        metric=metric,
        label=meta["label"],
        definition=meta["definition"],
        formula=meta["formula"],
        start=start,
        end=end,
        value=_num(shown),
        rows_used=len(all_rows),
        recomputed_value=_num(recomputed),
        verified=verified,
        sample_title="Largest sales lines behind this number",
        sample=[
            EvidenceLine(
                filename=filename,
                source_row=row.source_row,
                order_id=row.order_id,
                order_date=row.order_date,
                quantity=float(row.quantity),
                product=row.product,
                unit_price=float(row.unit_price),
                line_total=float(row.line_total),
            )
            for row, filename in all_rows[:10]
        ],
    )

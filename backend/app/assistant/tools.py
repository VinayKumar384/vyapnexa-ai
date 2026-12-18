"""The only things the assistant can do: read-only metric tools over the gold layer.

Every number the assistant may quote comes out of these functions. They reuse the same tested
queries as the dashboard, are scoped to one organization, and never write anything.
"""

from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.assistant.types import ToolSpec
from app.metrics import queries as q
from app.models import IngestionRun

PERIOD_PARAMS: dict[str, Any] = {
    "start": {"type": "string", "description": "First day, YYYY-MM-DD. Optional."},
    "end": {"type": "string", "description": "Last day, YYYY-MM-DD. Optional."},
    "last_days": {
        "type": "integer",
        "description": "Use the most recent N days of data instead of start and end.",
    },
}


class ToolError(Exception):
    pass


def _parse_day(value: Any, field: str) -> date | None:
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise ToolError(f"{field} must look like 2026-03-31.") from exc


def resolve_period(db: Session, org_id: int, args: dict[str, Any]) -> tuple[date, date]:
    bounds = q.data_bounds(db, org_id)
    if bounds is None:
        raise ToolError("There is no sales data yet. Upload a file first.")
    low, high = bounds
    last_days = args.get("last_days")
    if last_days not in (None, ""):
        try:
            days = int(last_days)
        except (TypeError, ValueError) as exc:
            raise ToolError("last_days must be a whole number.") from exc
        if not 1 <= days <= 3650:
            raise ToolError("last_days must be between 1 and 3650.")
        return max(low, high - timedelta(days=days - 1)), high
    start = max(_parse_day(args.get("start"), "start") or low, low)
    end = min(_parse_day(args.get("end"), "end") or high, high)
    if start > end:
        raise ToolError("start must not be after end.")
    return start, end


def _f(value: Decimal | int | float | None) -> float | None:
    return None if value is None else float(value)


def _period(start: date, end: date) -> dict[str, str]:
    return {"start": start.isoformat(), "end": end.isoformat()}


def get_data_coverage(db: Session, org_id: int, args: dict[str, Any]) -> dict[str, Any]:
    bounds = q.data_bounds(db, org_id)
    if bounds is None:
        return {"has_data": False}
    low, high = bounds
    total = q.kpis(db, org_id, None, None)
    runs = db.scalar(
        select(func.count(IngestionRun.id)).where(
            IngestionRun.organization_id == org_id, IngestionRun.status == "succeeded"
        )
    )
    return {
        "has_data": True,
        "first_date": low.isoformat(),
        "last_date": high.isoformat(),
        "sales_lines": total.lines,
        "files_loaded": int(runs or 0),
    }


def get_kpis(db: Session, org_id: int, args: dict[str, Any]) -> dict[str, Any]:
    start, end = resolve_period(db, org_id, args)
    now = q.kpis(db, org_id, start, end)
    prev_start, prev_end = q.previous_period(start, end)
    before = q.kpis(db, org_id, prev_start, prev_end)
    result: dict[str, Any] = {
        "period": _period(start, end),
        "revenue": _f(now.revenue),
        "orders": now.orders,
        "average_order_value": _f(now.aov),
        "units_sold": _f(now.units),
    }
    if before.lines > 0:
        change = None
        if before.revenue != 0:
            change = round(float((now.revenue - before.revenue) / before.revenue * 100), 1)
        result["previous_period"] = {
            **_period(prev_start, prev_end),
            "revenue": _f(before.revenue),
            "orders": before.orders,
            "revenue_change_pct": change,
        }
    return result


def get_top_products(db: Session, org_id: int, args: dict[str, Any]) -> dict[str, Any]:
    start, end = resolve_period(db, org_id, args)
    try:
        limit = int(args.get("limit") or 5)
    except (TypeError, ValueError) as exc:
        raise ToolError("limit must be a whole number.") from exc
    if not 1 <= limit <= 20:
        raise ToolError("limit must be between 1 and 20.")
    total = q.kpis(db, org_id, start, end).revenue or Decimal(1)
    return {
        "period": _period(start, end),
        "products": [
            {
                "product": p.product,
                "revenue": _f(p.revenue),
                "units": _f(p.units),
                "share_of_revenue_pct": round(float(p.revenue / total * 100), 1),
            }
            for p in q.top_products(db, org_id, start, end, limit)
        ],
    }


def get_sales_by_category(db: Session, org_id: int, args: dict[str, Any]) -> dict[str, Any]:
    start, end = resolve_period(db, org_id, args)
    total = q.kpis(db, org_id, start, end).revenue or Decimal(1)
    return {
        "period": _period(start, end),
        "categories": [
            {
                "category": c.category,
                "revenue": _f(c.revenue),
                "units": _f(c.units),
                "share_of_revenue_pct": round(float(c.revenue / total * 100), 1),
            }
            for c in q.categories(db, org_id, start, end)
        ],
    }


def get_sales_trend(db: Session, org_id: int, args: dict[str, Any]) -> dict[str, Any]:
    start, end = resolve_period(db, org_id, args)
    days = q.daily_trend(db, org_id, start, end)
    if not days:
        return {"period": _period(start, end), "days_with_sales": 0}
    ranked = sorted(days, key=lambda d: (d.revenue, d.day))
    total = sum((d.revenue for d in days), Decimal(0))
    return {
        "period": _period(start, end),
        "days_with_sales": len(days),
        "average_revenue_per_day_with_sales": _f(q.money(total / len(days))),
        "best_day": {"date": ranked[-1].day.isoformat(), "revenue": _f(ranked[-1].revenue)},
        "weakest_day": {"date": ranked[0].day.isoformat(), "revenue": _f(ranked[0].revenue)},
    }


ToolFn = Callable[[Session, int, dict[str, Any]], dict[str, Any]]

TOOLS: dict[str, tuple[ToolSpec, ToolFn]] = {
    "get_data_coverage": (
        ToolSpec(
            "get_data_coverage",
            "What data exists: first and last sales date, number of sales lines, files loaded.",
            {"type": "object", "properties": {}},
        ),
        get_data_coverage,
    ),
    "get_kpis": (
        ToolSpec(
            "get_kpis",
            "Revenue, orders, average order value and units sold for a period, with a "
            "comparison to the previous period of the same length when data exists.",
            {"type": "object", "properties": PERIOD_PARAMS},
        ),
        get_kpis,
    ),
    "get_top_products": (
        ToolSpec(
            "get_top_products",
            "Best-selling products by revenue for a period.",
            {
                "type": "object",
                "properties": {
                    **PERIOD_PARAMS,
                    "limit": {"type": "integer", "description": "How many products, 1 to 20."},
                },
            },
        ),
        get_top_products,
    ),
    "get_sales_by_category": (
        ToolSpec(
            "get_sales_by_category",
            "Revenue and units for each product category in a period.",
            {"type": "object", "properties": PERIOD_PARAMS},
        ),
        get_sales_by_category,
    ),
    "get_sales_trend": (
        ToolSpec(
            "get_sales_trend",
            "Best day, weakest day and average daily revenue in a period.",
            {"type": "object", "properties": PERIOD_PARAMS},
        ),
        get_sales_trend,
    ),
}


def tool_specs() -> list[ToolSpec]:
    return [spec for spec, _ in TOOLS.values()]


def run_tool(db: Session, org_id: int, name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Run one tool. Problems come back as {"error": ...} so the model can correct itself."""
    entry = TOOLS.get(name)
    if entry is None:
        return {"error": f"Unknown tool '{name}'. Available: {', '.join(TOOLS)}."}
    try:
        return entry[1](db, org_id, args if isinstance(args, dict) else {})
    except ToolError as exc:
        return {"error": str(exc)}

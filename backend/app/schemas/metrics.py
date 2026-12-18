from datetime import date

from pydantic import BaseModel


class KpiOut(BaseModel):
    key: str
    label: str
    value: float | None
    previous: float | None  # same metric for the previous period of equal length
    change_pct: float | None


class TrendPoint(BaseModel):
    date: date
    revenue: float
    orders: int


class ProductOut(BaseModel):
    product: str
    revenue: float
    units: float
    orders: int
    share_pct: float


class CategoryOut(BaseModel):
    category: str
    revenue: float
    units: float
    share_pct: float


class RangeOut(BaseModel):
    available_start: date
    available_end: date
    start: date
    end: date
    previous_start: date
    previous_end: date


class OverviewOut(BaseModel):
    has_data: bool
    range: RangeOut | None
    kpis: list[KpiOut]
    trend: list[TrendPoint]
    top_products: list[ProductOut]
    categories: list[CategoryOut]


class EvidenceLine(BaseModel):
    filename: str
    source_row: int
    order_id: str
    order_date: date
    product: str
    quantity: float
    unit_price: float
    line_total: float


class EvidenceOut(BaseModel):
    metric: str
    label: str
    definition: str
    formula: str
    start: date
    end: date
    value: float | None
    rows_used: int
    recomputed_value: float | None
    verified: bool
    sample_title: str
    sample: list[EvidenceLine]

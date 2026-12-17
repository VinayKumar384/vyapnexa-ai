"""Validation rules, declared as a Pandera schema. Each failing row gets one reason code."""

from datetime import date

import pandas as pd
import pandera.pandas as pa

# Reason codes stored in rejected_records.reason (the frontend maps them to plain words).
MISSING = {
    "order_id": "missing_order_id",
    "order_date": "missing_date",
    "product": "missing_product",
    "quantity": "missing_quantity",
    "unit_price": "missing_unit_price",
}
INVALID = {
    "order_date": "invalid_date",
    "quantity": "invalid_quantity",
    "unit_price": "invalid_unit_price",
}
RULE_REASONS = {
    "future_date": "future_date",
    "quantity_not_positive": "quantity_not_positive",
    "negative_price": "negative_price",
}
# When a row breaks several rules we report the first one, in this column order.
COLUMN_PRIORITY = ["order_id", "order_date", "product", "quantity", "unit_price"]


def build_schema(today: date) -> pa.DataFrameSchema:
    cutoff = pd.Timestamp(today)
    return pa.DataFrameSchema(
        {
            "order_id": pa.Column(str, nullable=False),
            "order_date": pa.Column(
                "datetime64[ns]",
                nullable=False,
                checks=pa.Check(lambda s: s <= cutoff, name="future_date"),
            ),
            "product": pa.Column(str, nullable=False),
            "category": pa.Column(str, nullable=True),
            "quantity": pa.Column(
                float,
                nullable=False,
                checks=pa.Check(lambda s: s > 0, name="quantity_not_positive"),
            ),
            "unit_price": pa.Column(
                float, nullable=False, checks=pa.Check(lambda s: s >= 0, name="negative_price")
            ),
        },
        strict=False,
    )


def find_invalid_rows(typed: pd.DataFrame, blank: pd.DataFrame, today: date) -> dict[int, str]:
    """Return {row index: reason} for every row that breaks a rule."""
    try:
        build_schema(today).validate(typed, lazy=True)
    except pa.errors.SchemaErrors as exc:
        failures = exc.failure_cases
    else:
        return {}

    # column -> {row index -> reason}
    found: dict[str, dict[int, str]] = {}
    for column, check, index in zip(
        failures["column"], failures["check"], failures["index"], strict=True
    ):
        if pd.isna(index) or column not in COLUMN_PRIORITY:
            continue
        row = int(index)
        if check == "not_nullable":
            was_blank = bool(blank.at[row, column])
            reason = MISSING[column] if was_blank else INVALID[column]
        else:
            reason = RULE_REASONS.get(str(check), str(check))
        found.setdefault(column, {}).setdefault(row, reason)

    reasons: dict[int, str] = {}
    for column in COLUMN_PRIORITY:
        for row, reason in found.get(column, {}).items():
            reasons.setdefault(row, reason)
    return reasons

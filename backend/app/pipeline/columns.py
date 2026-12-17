"""Column-name standardization: map whatever headers a shop uses to our canonical names."""

import re

from app.pipeline.errors import PipelineInputError

REQUIRED = ["order_id", "order_date", "product", "quantity", "unit_price"]
OPTIONAL = ["category"]

# Canonical name -> accepted header names (already normalized: lowercase, underscores).
SYNONYMS: dict[str, list[str]] = {
    "order_id": ["order_id", "invoice_no", "invoice_number", "invoice", "bill_no", "bill_number"],
    "order_date": ["order_date", "date", "invoice_date", "bill_date", "sale_date", "sales_date"],
    "product": ["product", "product_name", "item", "item_name", "description"],
    "category": ["category", "item_category", "product_category", "group"],
    "quantity": ["quantity", "qty", "units", "no_of_units"],
    "unit_price": ["unit_price", "price", "rate", "selling_price", "mrp"],
}


def normalize_header(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def map_columns(headers: list[str]) -> dict[str, str]:
    """Return {canonical_name: original_header}; raise if a required column is missing."""
    by_normalized: dict[str, str] = {}
    for header in headers:
        by_normalized.setdefault(normalize_header(header), header)

    mapping: dict[str, str] = {}
    for canonical, accepted in SYNONYMS.items():
        for candidate in accepted:
            if candidate in by_normalized:
                mapping[canonical] = by_normalized[candidate]
                break

    missing = [name for name in REQUIRED if name not in mapping]
    if missing:
        hints = "; ".join(f"{name} (e.g. {', '.join(SYNONYMS[name][:3])})" for name in missing)
        raise PipelineInputError(f"Missing required columns: {hints}.")
    return mapping

"""Generate the demo shop dataset, with deliberate errors and a ground-truth file.

Usage (from backend/):  python scripts/generate_sample_data.py

Writes two files into app/sample_data/:
  demo_shop_sales.csv            what a shopkeeper might export (Indian date format)
  demo_shop_sales.expected.json  exactly how many errors were injected, per kind

The pipeline tests compare the pipeline's findings against that ground truth, so the
data quality numbers are checked against known answers instead of being trusted.
"""

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
OUT_DIR = Path(__file__).resolve().parent.parent / "app" / "sample_data"

# (product, category, unit price in rupees)
CATALOG = [
    ("Basmati Rice 5kg", "Grocery", 540),
    ("Toor Dal 1kg", "Grocery", 165),
    ("Sunflower Oil 1L", "Grocery", 145),
    ("Tata Salt 1kg", "Grocery", 28),
    ("Sugar 1kg", "Grocery", 46),
    ("Aashirvaad Atta 5kg", "Grocery", 275),
    ("Mustard Oil 1L", "Grocery", 160),
    ("Ghee 500ml", "Grocery", 340),
    ("Haldi Powder 200g", "Spices", 60),
    ("Red Chilli Powder 200g", "Spices", 90),
    ("Maggi Noodles 12-pack", "Snacks", 168),
    ("Parle-G 10-pack", "Snacks", 100),
    ("Britannia Bread", "Bakery", 45),
    ("Tea Powder 250g", "Beverages", 130),
    ("Coffee 100g", "Beverages", 215),
    ("Amul Milk 1L", "Dairy", 68),
    ("Amul Butter 500g", "Dairy", 285),
    ("Eggs Dozen", "Dairy", 84),
    ("Onion 1kg", "Vegetables", 35),
    ("Potato 1kg", "Vegetables", 30),
    ("Tomato 1kg", "Vegetables", 40),
    ("Surf Excel 1kg", "Household", 130),
    ("Lifebuoy Soap 4-pack", "Household", 120),
    ("Colgate Toothpaste 200g", "Personal care", 110),
    ("Dettol Handwash 500ml", "Personal care", 95),
]

START = date(2026, 1, 1)
DAYS = 90
HEADER = ["Invoice No", "Date", "Item", "Category", "Qty", "Rate"]

# How many of each error to inject. Total rejected = sum of the first five kinds.
INJECT = {
    "invalid_date": 15,
    "future_date": 5,
    "quantity_not_positive": 10,
    "missing_product": 8,
    "invalid_unit_price": 6,
    "duplicate": 60,
}
RUPEE_PREFIXED_PRICES = 20  # valid rows written like "₹540": cleaned, not rejected


def build_clean_rows(rng: random.Random) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    invoice = 1
    for offset in range(DAYS):
        day = START + timedelta(days=offset)
        weekend = day.weekday() >= 5
        for _ in range(rng.randint(9, 15) + (4 if weekend else 0)):
            for product, category, price in rng.sample(CATALOG, rng.randint(1, 4)):
                rows.append(
                    {
                        "invoice": f"INV-{invoice:05d}",
                        "date": day,
                        "product": product,
                        "category": category,
                        "qty": rng.randint(1, 6),
                        "price": price,
                    }
                )
            invoice += 1
    return rows


def main() -> None:
    rng = random.Random(SEED)
    rows = build_clean_rows(rng)
    total_base = len(rows)

    # Pick distinct rows to corrupt; duplicates are copied only from rows left untouched.
    needed = sum(v for k, v in INJECT.items() if k != "duplicate") + RUPEE_PREFIXED_PRICES
    chosen = rng.sample(range(total_base), needed + INJECT["duplicate"])
    cursor = 0

    def take(count: int) -> list[int]:
        nonlocal cursor
        picked = chosen[cursor : cursor + count]
        cursor += count
        return picked

    text_date: dict[int, str] = {}
    for i in take(INJECT["invalid_date"]):
        text_date[i] = rng.choice(["31/02/2026", "13/13/2026", "yesterday", "00/00/0000", "N/A"])
    for i in take(INJECT["future_date"]):
        text_date[i] = "15/08/2099"
    for i in take(INJECT["quantity_not_positive"]):
        rows[i]["qty"] = rng.choice([0, -1, -2, -5])
    for i in take(INJECT["missing_product"]):
        rows[i]["product"] = ""
    text_price: dict[int, str] = {}
    for i in take(INJECT["invalid_unit_price"]):
        text_price[i] = rng.choice(["abc", "free", "Rs. fifty", "--"])
    for i in take(RUPEE_PREFIXED_PRICES):
        text_price[i] = f"₹{rows[i]['price']}"
    duplicate_sources = take(INJECT["duplicate"])

    def render(idx: int, row: dict[str, object]) -> list[object]:
        shown_date = text_date.get(idx) or row["date"].strftime("%d/%m/%Y")  # type: ignore[union-attr]
        shown_price = text_price.get(idx, row["price"])
        return [
            row["invoice"],
            shown_date,
            row["product"],
            row["category"],
            row["qty"],
            shown_price,
        ]

    lines = [render(i, row) for i, row in enumerate(rows)]
    for src in duplicate_sources:
        # An exact copy of an untouched row, inserted a little later in the file.
        position = min(len(lines), src + rng.randint(1, 40))
        lines.insert(position, render(src, rows[src]))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "demo_shop_sales.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        writer.writerows(lines)

    rejected = sum(v for k, v in INJECT.items() if k != "duplicate")
    expected = {
        "rows_in": len(lines),
        "duplicates_removed": INJECT["duplicate"],
        "rows_rejected": rejected,
        "rows_clean": len(lines) - INJECT["duplicate"] - rejected,
        "rejected_by_reason": {k: v for k, v in INJECT.items() if k != "duplicate"},
        "rupee_prefixed_prices_cleaned": RUPEE_PREFIXED_PRICES,
    }
    (OUT_DIR / "demo_shop_sales.expected.json").write_text(
        json.dumps(expected, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(expected, indent=2))


if __name__ == "__main__":
    main()

"""Check that every number in an answer can be traced to a tool result.

The model is only allowed to quote numbers the tools produced (plus numbers the user typed and
dates). Anything else, including arithmetic the model did itself, is flagged to the user.
"""

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def _to_decimal(text: str) -> Decimal | None:
    try:
        return Decimal(text.replace(",", ""))
    except Exception:
        return None


def _collect(value: Any, numbers: set[Decimal], list_sizes: list[int]) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, int | float):
        number = Decimal(str(value))
        numbers.update({number, -number})  # "down 2.6%" quotes -2.6 without its sign
    elif isinstance(value, str):
        for match in ISO_DATE.finditer(value):
            numbers.update(Decimal(int(part)) for part in match.groups())
        # Digits inside names such as "Basmati Rice 5kg" are data, so they may be quoted.
        numbers.update(d for t in NUMBER.findall(value) if (d := _to_decimal(t)) is not None)
    elif isinstance(value, dict):
        for item in value.values():
            _collect(item, numbers, list_sizes)
    elif isinstance(value, list):
        list_sizes.append(len(value))
        for item in value:
            _collect(item, numbers, list_sizes)


def allowed_numbers(sources: list[Any]) -> tuple[set[Decimal], int]:
    """Numbers found in the given values, and the longest list (so "1." ranks are allowed)."""
    numbers: set[Decimal] = set()
    sizes: list[int] = []
    for source in sources:
        if isinstance(source, str):
            numbers.update(d for t in NUMBER.findall(source) if (d := _to_decimal(t)) is not None)
        _collect(source, numbers, sizes)
    return numbers, max(sizes, default=0)


def _matches(token: Decimal, decimals: int, allowed: set[Decimal]) -> bool:
    step = Decimal(1).scaleb(-decimals)
    return any(a.quantize(step, rounding=ROUND_HALF_UP) == token for a in allowed)


def unverified_numbers(answer: str, sources: list[Any]) -> list[str]:
    """Numbers in `answer` that appear in none of `sources` (question, tool args, tool results)."""
    allowed, longest_list = allowed_numbers(sources)
    text = ISO_DATE.sub(" ", answer)
    bad: list[str] = []
    for raw in NUMBER.findall(text):
        token = raw.rstrip(",")
        value = _to_decimal(token)
        if value is None:
            continue
        decimals = len(token.split(".")[1]) if "." in token else 0
        if _matches(value, decimals, allowed):
            continue
        if decimals == 0 and 1 <= value <= longest_list:
            continue  # rank numbers such as "1." or "top 3"
        if token not in bad:
            bad.append(token)
    return bad

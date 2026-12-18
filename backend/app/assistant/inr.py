"""Indian number formatting: ₹14,31,313 (lakh and crore grouping)."""


def group_indian(digits: str) -> str:
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    parts: list[str] = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join([*parts, tail])


def format_number(value: float) -> str:
    whole, _, fraction = f"{abs(value):.2f}".partition(".")
    text = group_indian(whole)
    if fraction != "00":
        text += f".{fraction}"
    return f"-{text}" if value < 0 else text


def rupees(value: float) -> str:
    return f"₹{format_number(value)}"

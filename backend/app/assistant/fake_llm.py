"""A scripted stand-in for a language model.

It lets the whole assistant run, be tested and be demoed with no API key and no cost. It picks
tools from keywords in the question and writes the answer from the tool results with plain
templates. It is not an AI model, and the UI says so.
"""

import re
from typing import Any

from app.assistant.inr import format_number, rupees
from app.assistant.types import LLMResponse, Message, ToolCall, ToolSpec

LAST_DAYS = re.compile(r"last\s+(\d{1,3})\s+days?")


class FakeLLM:
    name = "demo"
    live = False

    def generate(self, system: str, messages: list[Message], tools: list[ToolSpec]) -> LLMResponse:
        results = [m for m in messages if m.role == "tool" and m.tool_call and m.result]
        if results:
            return LLMResponse(text=_compose(results), tool_calls=[])
        question = next((m.text or "" for m in messages if m.role == "user"), "")
        calls = _plan(question)
        if not calls:
            return LLMResponse(
                text=(
                    "I can answer questions about revenue, orders, average order value, top "
                    "products, categories and sales trends. Try: 'What were my top products?'"
                ),
                tool_calls=[],
            )
        return LLMResponse(text=None, tool_calls=calls)


def _plan(question: str) -> list[ToolCall]:
    text = question.lower()
    args: dict[str, Any] = {}
    if match := LAST_DAYS.search(text):
        args["last_days"] = int(match.group(1))
    elif "last week" in text:
        args["last_days"] = 7
    elif "last month" in text:
        args["last_days"] = 30

    def call(name: str, extra: dict[str, Any] | None = None) -> ToolCall:
        return ToolCall(name, {**args, **(extra or {})})

    if re.search(r"trend|best day|worst day|weakest|daily|which day", text):
        return [call("get_sales_trend")]
    if re.search(r"top|best|selling|product|item", text):
        limit = re.search(r"top\s+(\d{1,2})", text)
        return [call("get_top_products", {"limit": int(limit.group(1))} if limit else None)]
    if "categor" in text:
        return [call("get_sales_by_category")]
    if re.search(r"what data|coverage|how much data|date range|which dates", text):
        return [ToolCall("get_data_coverage", {})]
    if re.search(
        r"revenue|sales|orders?|average|aov|units|kpi|total|how (much|many)|compare", text
    ):
        return [call("get_kpis")]
    return []


def _units(value: float) -> str:
    return f"{format_number(value)} {'unit' if value == 1 else 'units'}"


def _compose(results: list[Message]) -> str:
    lines: list[str] = []
    for message in results:
        data = message.result or {}
        if "error" in data:
            lines.append(f"I could not answer that: {data['error']}")
            continue
        name = message.tool_call.name if message.tool_call else ""
        period = data.get("period")
        span = f" from {period['start']} to {period['end']}" if period else ""
        if name == "get_kpis":
            lines.append(
                f"Revenue{span} was {rupees(data['revenue'])} from {format_number(data['orders'])} "
                f"orders, an average of {rupees(data['average_order_value'] or 0)} per order, "
                f"with {format_number(data['units_sold'])} units sold."
            )
            previous = data.get("previous_period")
            if previous and previous.get("revenue_change_pct") is not None:
                pct = previous["revenue_change_pct"]
                direction = "up" if pct >= 0 else "down"
                lines.append(
                    f"That is {direction} {abs(pct)}% on the previous period "
                    f"({previous['start']} to {previous['end']}), when revenue was "
                    f"{rupees(previous['revenue'])}."
                )
        elif name == "get_top_products":
            lines.append(f"Top products by revenue{span}:")
            for rank, item in enumerate(data["products"], start=1):
                lines.append(
                    f"{rank}. {item['product']}: {rupees(item['revenue'])} "
                    f"({item['share_of_revenue_pct']}% of revenue, "
                    f"{_units(item['units'])})"
                )
        elif name == "get_sales_by_category":
            lines.append(f"Revenue by category{span}:")
            for item in data["categories"]:
                lines.append(
                    f"- {item['category']}: {rupees(item['revenue'])} "
                    f"({item['share_of_revenue_pct']}% of revenue)"
                )
        elif name == "get_sales_trend":
            if not data.get("days_with_sales"):
                lines.append(f"There were no sales{span}.")
            else:
                best, weak = data["best_day"], data["weakest_day"]
                lines.append(
                    f"Across {data['days_with_sales']} days with sales{span}, the best day was "
                    f"{best['date']} with {rupees(best['revenue'])} and the weakest was "
                    f"{weak['date']} with {rupees(weak['revenue'])}. The average was "
                    f"{rupees(data['average_revenue_per_day_with_sales'])} per day."
                )
        elif name == "get_data_coverage":
            if not data.get("has_data"):
                lines.append("There is no sales data yet. Upload a file first.")
            else:
                lines.append(
                    f"Your data runs from {data['first_date']} to {data['last_date']}, with "
                    f"{format_number(data['sales_lines'])} sales lines from "
                    f"{data['files_loaded']} file(s)."
                )
    return "\n".join(lines)

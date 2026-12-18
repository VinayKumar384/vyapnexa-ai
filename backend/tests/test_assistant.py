"""Assistant tests. Numbers come from the same hand-checked sample as test_metrics.py."""

import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1 import assistant as assistant_api
from app.assistant.agent import ask
from app.assistant.fake_llm import FakeLLM
from app.assistant.gemini import GeminiLLM
from app.assistant.inr import rupees
from app.assistant.tools import run_tool
from app.assistant.types import LLM, LLMError, LLMResponse, Message, ToolCall, ToolSpec
from app.assistant.verify import unverified_numbers
from app.models import Organization
from tests.test_metrics import FILE_A, _upload


@pytest.fixture(autouse=True)
def _fresh_limiter() -> None:
    assistant_api.limiter.reset()


class ScriptedLLM:
    """Plays back prepared replies so the agent loop can be tested exactly."""

    name = "scripted"
    live = True

    def __init__(self, replies: list[LLMResponse]) -> None:
        self.replies = replies
        self.seen: list[list[Message]] = []

    def generate(self, system: str, messages: list[Message], tools: list[ToolSpec]) -> LLMResponse:
        self.seen.append(list(messages))
        return self.replies.pop(0)


def _load(api_client: TestClient) -> None:
    assert _upload(api_client, "a.csv", FILE_A).status_code == 201


@pytest.fixture
def shop(api_client: TestClient, db: Session) -> int:
    """Organization id of the shop that file A was uploaded to (the API's demo business)."""
    _load(api_client)
    return db.scalars(select(Organization.id).where(Organization.name == "Demo business")).one()


# ---- number formatting and verification -------------------------------------------------


def test_indian_rupee_formatting() -> None:
    assert rupees(1431313) == "₹14,31,313"
    assert rupees(999) == "₹999"
    assert rupees(100000) == "₹1,00,000"
    assert rupees(1234.5) == "₹1,234.50"


def test_verifier_accepts_traced_numbers_and_dates() -> None:
    sources: list[Any] = [
        "revenue last 7 days",
        {"revenue": 570.0, "period": {"start": "2025-03-01", "end": "2025-03-05"}, "share": 52.6},
    ]
    answer = "Revenue from 2025-03-01 to 5 Mar 2025 was ₹570 (52.6% share) over the last 7 days."
    assert unverified_numbers(answer, sources) == []


def test_verifier_flags_numbers_the_model_made_up_or_calculated() -> None:
    sources: list[Any] = [{"revenue": 570.0, "orders": 3}]
    assert unverified_numbers("Revenue was ₹5,700.", sources) == ["5,700"]
    assert unverified_numbers("Revenue was ₹570 across 4 orders", sources) == ["4"]
    # 570 / 3 = 190 is arithmetic by the model, not a tool result, so it is flagged.
    assert unverified_numbers("That is ₹190 per order.", sources) == ["190"]


def test_verifier_allows_digits_in_names_and_drops_of_negative_changes() -> None:
    sources: list[Any] = [
        {"products": [{"product": "Basmati Rice 5kg"}, {"product": "Ghee 500ml"}]}
    ]
    assert unverified_numbers("Basmati Rice 5kg and Ghee 500ml lead.", sources) == []
    assert unverified_numbers("Revenue is down 2.6%.", [{"revenue_change_pct": -2.6}]) == []
    assert unverified_numbers("Revenue is down 2.7%.", [{"revenue_change_pct": -2.6}]) == ["2.7"]


def test_verifier_allows_rounding_to_the_decimals_shown() -> None:
    assert unverified_numbers("About 1,193 per order", [{"aov": 1193.4}]) == []
    assert unverified_numbers("1,193.40 per order", [{"aov": 1193.4}]) == []
    assert unverified_numbers("1,194 per order", [{"aov": 1193.4}]) == ["1,194"]


# ---- tools ---------------------------------------------------------------------------------


def test_tools_return_hand_checked_numbers(db: Session, shop: int) -> None:
    kpis = run_tool(db, shop, "get_kpis", {})
    assert (kpis["revenue"], kpis["orders"], kpis["average_order_value"]) == (570.0, 3, 190.0)

    recent = run_tool(db, shop, "get_kpis", {"last_days": 4})  # 2 to 5 March
    assert recent["period"] == {"start": "2025-03-02", "end": "2025-03-05"}
    assert recent["revenue"] == 220.0
    assert recent["previous_period"]["revenue"] == 350.0
    assert recent["previous_period"]["revenue_change_pct"] == -37.1

    top = run_tool(db, shop, "get_top_products", {"limit": 2})
    assert [(p["product"], p["revenue"]) for p in top["products"]] == [
        ("Rice", 300.0),
        ("Dal", 150.0),
    ]

    trend = run_tool(db, shop, "get_sales_trend", {})
    assert trend["best_day"] == {"date": "2025-03-01", "revenue": 350.0}
    assert trend["weakest_day"] == {"date": "2025-03-05", "revenue": 100.0}


def test_tools_never_leak_another_organizations_data(db: Session, shop: int) -> None:
    other = Organization(name="Other shop")
    db.add(other)
    db.commit()
    assert run_tool(db, other.id, "get_kpis", {}) == {
        "error": "There is no sales data yet. Upload a file first."
    }


def test_tool_errors_are_returned_not_raised(db: Session, org: Organization) -> None:
    assert "Unknown tool" in run_tool(db, org.id, "drop_tables", {})["error"]
    assert "no sales data" in run_tool(db, org.id, "get_kpis", {})["error"]


def test_tool_argument_validation(db: Session, shop: int) -> None:
    assert "between" in run_tool(db, shop, "get_kpis", {"last_days": 0})["error"]
    assert "2026-03-31" in run_tool(db, shop, "get_kpis", {"start": "tomorrow"})["error"]
    assert "between" in run_tool(db, shop, "get_top_products", {"limit": 99})["error"]
    assert (
        "after"
        in run_tool(db, shop, "get_kpis", {"start": "2025-03-05", "end": "2025-03-01"})["error"]
    )


# ---- agent loop ---------------------------------------------------------------------------


def test_agent_runs_requested_tools_and_feeds_results_back(db: Session, shop: int) -> None:
    llm = ScriptedLLM(
        [
            LLMResponse(None, [ToolCall("get_kpis", {})]),
            LLMResponse("Revenue was ₹570 from 3 orders.", []),
        ]
    )
    answer = ask(db, shop, llm, "How did I do?")

    assert answer.text == "Revenue was ₹570 from 3 orders."
    assert answer.verified
    assert [s.tool for s in answer.steps] == ["get_kpis"]
    tool_message = llm.seen[1][-1]
    assert tool_message.role == "tool" and tool_message.result is not None
    assert tool_message.result["revenue"] == 570.0


def test_agent_flags_an_answer_with_an_invented_number(db: Session, shop: int) -> None:
    llm = ScriptedLLM(
        [LLMResponse(None, [ToolCall("get_kpis", {})]), LLMResponse("Revenue was ₹9,999.", [])]
    )
    answer = ask(db, shop, llm, "Revenue?")
    assert not answer.verified
    assert answer.unverified == ["9,999"]


def test_agent_gives_up_after_the_step_limit(db: Session, org: Organization) -> None:
    loop = ScriptedLLM([LLMResponse(None, [ToolCall("get_data_coverage", {})]) for _ in range(10)])
    with pytest.raises(LLMError, match="could not finish"):
        ask(db, org.id, loop, "Anything", max_steps=3)
    assert len(loop.replies) == 7  # exactly 3 model calls were made


def test_unknown_tool_requests_do_not_crash_the_agent(db: Session, org: Organization) -> None:
    llm = ScriptedLLM(
        [
            LLMResponse(None, [ToolCall("delete_everything", {})]),
            LLMResponse("I can't do that.", []),
        ]
    )
    answer = ask(db, org.id, llm, "Delete all my data")
    assert answer.steps[0].result["error"].startswith("Unknown tool")
    assert answer.verified


# ---- demo model ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What were my top 2 products?", ["Rice", "₹300", "52.6%"]),
        ("Show sales by category", ["Grocery", "₹450", "Care", "₹120"]),
        ("What is my revenue?", ["₹570", "3 orders", "₹190"]),
        ("Which day was my best day?", ["2025-03-01", "₹350"]),
        ("What data do I have?", ["2025-03-01", "2025-03-05", "4 sales lines"]),
        ("Revenue in the last 4 days", ["down 37.1%", "₹350"]),
    ],
)
def test_demo_model_answers_from_tools_and_passes_the_number_check(
    db: Session, shop: int, question: str, expected: list[str]
) -> None:
    answer = ask(db, shop, FakeLLM(), question)
    for fragment in expected:
        assert fragment in answer.text, answer.text
    assert answer.verified, answer.unverified
    assert not answer.live


def test_demo_model_is_honest_when_there_is_no_data(db: Session, org: Organization) -> None:
    answer = ask(db, org.id, FakeLLM(), "What is my revenue?")
    assert "no sales data yet" in answer.text


def test_demo_model_declines_unrelated_questions(db: Session, org: Organization) -> None:
    answer = ask(db, org.id, FakeLLM(), "Write me a poem")
    assert answer.steps == []
    assert "top products" in answer.text


# ---- gemini adapter (mocked HTTP: no key, no network) --------------------------------------


def _gemini(handler: Any) -> GeminiLLM:
    return GeminiLLM(
        "test-key", "gemini-test", httpx.Client(transport=httpx.MockTransport(handler))
    )


def test_gemini_sends_tools_and_parses_function_calls_with_signature() -> None:
    seen: dict[str, Any] = {}
    model_parts = [
        {
            "functionCall": {"id": "c1", "name": "get_kpis", "args": {"last_days": 7}},
            "thoughtSignature": "SIG",
        }
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["key"] = request.headers["x-goog-api-key"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200, json={"candidates": [{"content": {"role": "model", "parts": model_parts}}]}
        )

    reply = _gemini(handler).generate(
        "sys", [Message(role="user", text="hi")], [ToolSpec("get_kpis", "d", {"type": "object"})]
    )

    assert seen["url"].endswith("/models/gemini-test:generateContent")
    assert seen["key"] == "test-key"
    assert "key=" not in seen["url"]  # the key travels in a header, never in the URL
    assert seen["body"]["tools"][0]["functionDeclarations"][0]["name"] == "get_kpis"
    assert seen["body"]["system_instruction"]["parts"][0]["text"] == "sys"
    assert reply.tool_calls == [ToolCall("get_kpis", {"last_days": 7}, "c1")]
    assert reply.raw == model_parts


def test_gemini_replays_model_parts_and_returns_function_responses() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": "Done."}]}}]}
        )

    call = ToolCall("get_kpis", {}, "c1")
    raw = [
        {"functionCall": {"id": "c1", "name": "get_kpis", "args": {}}, "thoughtSignature": "SIG"}
    ]
    history = [
        Message(role="user", text="revenue?"),
        Message(role="assistant", tool_calls=[call], raw=raw),
        Message(role="tool", tool_call=call, result={"revenue": 570.0}),
    ]
    reply = _gemini(handler).generate("sys", history, [])

    contents = bodies[0]["contents"]
    assert contents[1] == {"role": "model", "parts": raw}  # signature and id preserved untouched
    assert contents[2] == {
        "role": "user",
        "parts": [
            {
                "functionResponse": {
                    "name": "get_kpis",
                    "id": "c1",
                    "response": {"result": {"revenue": 570.0}},
                }
            }
        ],
    }
    assert reply.text == "Done." and reply.tool_calls == []


@pytest.mark.parametrize(
    ("status", "fragment"),
    [(429, "quota"), (403, "GEMINI_API_KEY"), (404, "GEMINI_MODEL"), (500, "status 500")],
)
def test_gemini_http_errors_become_friendly_messages(status: int, fragment: str) -> None:
    llm = _gemini(
        lambda request: httpx.Response(status, json={"error": {"message": "secret detail"}})
    )
    with pytest.raises(LLMError) as error:
        llm.generate("s", [Message(role="user", text="q")], [])
    assert fragment in str(error.value)
    assert "secret detail" not in str(error.value)


def test_gemini_empty_answer_is_an_error() -> None:
    llm = _gemini(lambda request: httpx.Response(200, json={"candidates": []}))
    with pytest.raises(LLMError, match="no answer"):
        llm.generate("s", [Message(role="user", text="q")], [])


def test_gemini_network_failure_is_an_error() -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(LLMError, match="Could not reach"):
        _gemini(boom).generate("s", [Message(role="user", text="q")], [])


# ---- API ---------------------------------------------------------------------------------


def test_ask_endpoint_returns_answer_steps_and_verification(api_client: TestClient) -> None:
    _load(api_client)
    body = api_client.post("/api/v1/assistant/ask", json={"question": "What is my revenue?"}).json()

    assert "₹570" in body["answer"]
    assert body["verified"] is True and body["used_data"] is True
    assert body["live_model"] is False and body["provider"] == "demo"
    assert body["steps"][0]["tool"] == "get_kpis"
    assert body["steps"][0]["result"]["revenue"] == 570.0


def test_ask_endpoint_validates_the_question(api_client: TestClient) -> None:
    assert api_client.post("/api/v1/assistant/ask", json={"question": ""}).status_code == 422
    assert api_client.post("/api/v1/assistant/ask", json={"question": "x" * 501}).status_code == 422


def test_ask_endpoint_reports_a_missing_gemini_key(api_client: TestClient, settings: Any) -> None:
    settings.llm_provider = "gemini"
    settings.gemini_api_key = None
    response = api_client.post("/api/v1/assistant/ask", json={"question": "hi"})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_ask_endpoint_turns_provider_failures_into_503(api_client: TestClient) -> None:
    class Broken:
        name = "broken"
        live = True

        def generate(
            self, system: str, messages: list[Message], tools: list[ToolSpec]
        ) -> LLMResponse:
            raise LLMError("The free AI quota is used up for now. Wait a minute and try again.")

    from app.main import app

    broken: LLM = Broken()
    app.dependency_overrides[assistant_api.get_llm] = lambda: broken
    response = api_client.post("/api/v1/assistant/ask", json={"question": "hi"})
    assert response.status_code == 503
    assert "quota" in response.json()["detail"]


def test_ask_endpoint_is_rate_limited(api_client: TestClient, settings: Any) -> None:
    settings.assistant_requests_per_minute = 2
    codes = [
        api_client.post("/api/v1/assistant/ask", json={"question": "hi"}).status_code
        for _ in range(3)
    ]
    assert codes == [200, 200, 429]

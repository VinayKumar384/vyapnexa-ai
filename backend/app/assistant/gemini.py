"""Google Gemini adapter (REST, function calling). Free tier keys come from Google AI Studio.

Gemini may attach a "thought signature" and a call id to its function calls. Both must be sent
back unchanged, so the model's own content parts are stored on the message and replayed as-is.
"""

from typing import Any

import httpx

from app.assistant.types import LLMError, LLMResponse, Message, ToolCall, ToolSpec

BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiLLM:
    live = True

    def __init__(self, api_key: str, model: str, client: httpx.Client | None = None) -> None:
        self.name = f"gemini:{model}"
        self._model = model
        self._api_key = api_key
        self._client = client or httpx.Client(timeout=30)

    def generate(self, system: str, messages: list[Message], tools: list[ToolSpec]) -> LLMResponse:
        body = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": _contents(messages),
            "tools": [
                {
                    "functionDeclarations": [
                        {"name": t.name, "description": t.description, "parameters": t.parameters}
                        for t in tools
                    ]
                }
            ],
            "generationConfig": {"temperature": 0},
        }
        try:
            response = self._client.post(
                f"{BASE_URL}/{self._model}:generateContent",
                headers={"x-goog-api-key": self._api_key},  # never logged or echoed
                json=body,
            )
        except httpx.HTTPError as exc:
            raise LLMError(
                "Could not reach the AI service. Check your internet connection."
            ) from exc
        if response.status_code != 200:
            raise LLMError(_explain(response.status_code, self._model))
        return _parse(response.json())


def _explain(status: int, model: str) -> str:
    if status == 429:
        return "The free AI quota is used up for now. Wait a minute and try again."
    if status in (400, 401, 403):
        return "The AI service rejected the request. Check that GEMINI_API_KEY is valid."
    if status == 404:
        return f"The model '{model}' was not found. Set GEMINI_MODEL to an available model."
    return f"The AI service returned an error (status {status})."


def _contents(messages: list[Message]) -> list[dict[str, Any]]:
    contents: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []

    def flush() -> None:
        if pending:
            contents.append({"role": "user", "parts": list(pending)})
            pending.clear()

    for message in messages:
        if message.role == "tool" and message.tool_call is not None:
            response: dict[str, Any] = {
                "name": message.tool_call.name,
                "response": {"result": message.result},
            }
            if message.tool_call.id:
                response["id"] = message.tool_call.id
            pending.append({"functionResponse": response})
            continue
        flush()
        if message.role == "user":
            contents.append({"role": "user", "parts": [{"text": message.text or ""}]})
        elif message.raw is not None:
            contents.append({"role": "model", "parts": message.raw})
        else:
            contents.append({"role": "model", "parts": [{"text": message.text or ""}]})
    flush()
    return contents


def _parse(payload: dict[str, Any]) -> LLMResponse:
    candidates = payload.get("candidates") or []
    if not candidates:
        raise LLMError("The AI service gave no answer. Try rephrasing the question.")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    texts = [p["text"] for p in parts if "text" in p and not p.get("thought")]
    calls = [
        ToolCall(
            name=p["functionCall"]["name"],
            args=p["functionCall"].get("args") or {},
            id=p["functionCall"].get("id") or "",
        )
        for p in parts
        if "functionCall" in p
    ]
    return LLMResponse(text="".join(texts) or None, tool_calls=calls, raw=parts)

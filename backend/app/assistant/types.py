"""Provider-neutral message types shared by the agent and the LLM adapters."""

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol


class LLMError(Exception):
    """A problem with the model provider, with a message that is safe to show to the user."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON schema for the arguments


@dataclass(frozen=True)
class ToolCall:
    name: str
    args: dict[str, Any]
    id: str = ""  # some providers give each call an id that must be echoed back


@dataclass
class Message:
    role: Literal["user", "assistant", "tool"]
    text: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)  # assistant messages
    tool_call: ToolCall | None = None  # tool messages: the call this result answers
    result: dict[str, Any] | None = None  # tool messages
    raw: Any = None  # provider-specific payload that must be sent back unchanged


@dataclass
class LLMResponse:
    text: str | None
    tool_calls: list[ToolCall]
    raw: Any = None


class LLM(Protocol):
    name: str
    live: bool  # False for the built-in scripted model

    def generate(
        self, system: str, messages: list[Message], tools: list[ToolSpec]
    ) -> LLMResponse: ...

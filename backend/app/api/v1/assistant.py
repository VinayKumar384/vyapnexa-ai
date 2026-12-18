"""Ask a question in plain language; get an answer, the tools used, and a number check."""

import time
from collections import defaultdict, deque
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.assistant.agent import ask
from app.assistant.fake_llm import FakeLLM
from app.assistant.gemini import GeminiLLM
from app.assistant.types import LLM, LLMError
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models import Organization
from app.schemas.assistant import AnswerOut, AskIn, StepOut
from app.services.organizations import get_current_organization

router = APIRouter(prefix="/assistant", tags=["assistant"])

Db = Annotated[Session, Depends(get_db)]
Org = Annotated[Organization, Depends(get_current_organization)]
Config = Annotated[Settings, Depends(get_settings)]


class RateLimiter:
    """Per-client sliding window, in memory. Protects the free AI quota from a single caller."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        window = self._hits[key]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= limit:
            return False
        window.append(now)
        return True

    def reset(self) -> None:
        self._hits.clear()


limiter = RateLimiter()


def get_llm(settings: Config) -> LLM:
    if settings.llm_provider == "gemini":
        if settings.gemini_api_key is None:
            raise HTTPException(503, "GEMINI_API_KEY is not set on the server.")
        return GeminiLLM(settings.gemini_api_key.get_secret_value(), settings.gemini_model)
    return FakeLLM()


@router.post("/ask", response_model=AnswerOut)
def ask_question(
    body: AskIn,
    request: Request,
    db: Db,
    org: Org,
    settings: Config,
    llm: Annotated[LLM, Depends(get_llm)],
) -> AnswerOut:
    client = request.client.host if request.client else "unknown"
    if not limiter.allow(client, settings.assistant_requests_per_minute):
        raise HTTPException(429, "Too many questions. Wait a minute and try again.")
    try:
        result = ask(db, org.id, llm, body.question, settings.assistant_max_steps)
    except LLMError as exc:
        raise HTTPException(503, str(exc)) from exc
    return AnswerOut(
        answer=result.text,
        verified=result.verified,
        unverified_numbers=result.unverified,
        used_data=bool(result.steps),
        live_model=result.live,
        provider=result.provider,
        steps=[StepOut(tool=s.tool, args=s.args, result=s.result) for s in result.steps],
    )

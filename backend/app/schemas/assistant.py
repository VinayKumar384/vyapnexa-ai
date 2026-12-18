from typing import Any

from pydantic import BaseModel, Field


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class StepOut(BaseModel):
    tool: str
    args: dict[str, Any]
    result: dict[str, Any]


class AnswerOut(BaseModel):
    answer: str
    verified: bool  # every number in the answer was found in the tool results
    unverified_numbers: list[str]
    used_data: bool
    live_model: bool  # False when the scripted demo model answered
    provider: str
    steps: list[StepOut]

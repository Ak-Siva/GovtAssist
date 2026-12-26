from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content cannot be blank.")
        return value


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    language: Literal["auto", "ta", "en"] = "auto"
    session_id: str | None = Field(default=None, max_length=100)
    history: list[ChatTurn] = Field(default_factory=list, max_length=8)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank.")
        return value


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    detected_language: Literal["ta", "en", "unknown"]
    service_id: str | None = None
    task_status: str = "in_progress"
    task_plan: list[dict] = Field(default_factory=list)
    current_step: str | None = None
    next_step: str | None = None
    sources: list[dict[str, str]] = Field(default_factory=list)
    safety_notice: str | None = None

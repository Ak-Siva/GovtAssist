from typing import Literal
from pydantic import BaseModel, Field

class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    language: Literal["auto", "ta", "en"] = "auto"
    session_id: str | None = Field(default=None, max_length=100)
    history: list[ChatTurn] = Field(default_factory=list, max_length=8)

class ChatResponse(BaseModel):
    reply: str
    detected_language: Literal["ta", "en", "unknown"]
    service_id: str | None = None
    next_step: str | None = None
    sources: list[dict[str, str]] = Field(default_factory=list)
    safety_notice: str | None = None

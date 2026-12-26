from typing import Literal
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    language: Literal["auto", "ta", "en"] = "auto"
    session_id: str | None = Field(default=None, max_length=100)

class ChatResponse(BaseModel):
    reply: str
    detected_language: Literal["ta", "en", "unknown"]
    service_id: str | None = None
    next_step: str | None = None
    sources: list[dict[str, str]] = []
    safety_notice: str | None = None

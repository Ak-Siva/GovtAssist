from typing import TypedDict, Literal


class AgentState(TypedDict, total=False):
    user_message: str
    requested_language: str
    conversation_history: list[dict[str, str]]
    detected_language: Literal["ta", "en", "unknown"]
    intent: str
    service_id: str | None
    scenario: str | None
    needs_clarification: bool
    clarification_question: str | None
    retrieved_guidance: list[dict[str, str]]
    sources: list[dict[str, str]]
    knowledge_verified: bool
    service_name: str | None
    service_portal: str | None
    draft_reply: str
    final_reply: str
    next_step: str | None
    safety_notice: str | None

from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from app.config import settings
from app.agents.prompts import SYSTEM_BASE
from app.agents.state import AgentState

class IntentResult(BaseModel):
    detected_language: str = Field(description="Use ta, en, or unknown")
    intent: str = Field(description="Short intent label such as apply_service, track_service, correction, general_question")
    service_id: str | None = Field(description="Known service identifier, or null")
    needs_clarification: bool
    clarification_question: str | None

def get_llm():
    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0.2,
    )

def understand_request(state: AgentState) -> dict:
    llm = get_llm().with_structured_output(IntentResult)
    prompt = (
        SYSTEM_BASE
        + "\nAnalyse the citizen message. Do not answer it yet. "
        + "Recognize likely service only when reasonably clear. "
        + "Known initial service IDs: pan_new, ration_member_add, aadhaar_guidance, voter_id_guidance, certificate_guidance.\n"
        + f"Requested language: {state.get('requested_language', 'auto')}\n"
        + f"Citizen message: {state['user_message']}"
    )
    result = llm.invoke(prompt)
    lang = result.detected_language if result.detected_language in ("ta", "en") else "unknown"
    return {
        "detected_language": lang,
        "intent": result.intent,
        "service_id": result.service_id,
        "needs_clarification": result.needs_clarification,
        "clarification_question": result.clarification_question,
    }

def retrieve_guidance(state: AgentState) -> dict:
    # Deliberately empty until verified official-source ingestion is implemented.
    # Do not put guessed rules or requirements in this catalogue.
    return {"retrieved_guidance": []}

def compose_response(state: AgentState) -> dict:
    llm = get_llm()
    guidance = state.get("retrieved_guidance", [])
    if state.get("needs_clarification") and state.get("clarification_question"):
        prompt = (
            SYSTEM_BASE
            + "\nAsk only this one clarification question, naturally translated into the detected language. "
            + f"\nQuestion: {state['clarification_question']}"
        )
    else:
        prompt = (
            SYSTEM_BASE
            + "\nHelp the citizen with their request. The source-backed guidance below may be empty. "
            + "If it is empty, clearly state that current official requirements have not yet been verified; "
            + "do not invent them. Give a practical next step and explain that the citizen completes "
            + "authentication, payment and final submission on the official portal.\n"
            + f"Detected language: {state.get('detected_language', 'unknown')}\n"
            + f"Intent: {state.get('intent', 'unknown')}\n"
            + f"Service: {state.get('service_id')}\n"
            + f"Verified guidance: {guidance}\n"
            + f"Citizen message: {state['user_message']}"
        )
    response = llm.invoke(prompt)
    return {"draft_reply": response.content}

def safety_check(state: AgentState) -> dict:
    notice = (
        "For your safety, do not share OTPs, passwords, PINs, payment details or full identity numbers here. "
        "Complete authentication, payment and final submission yourself on the official government website."
    )
    return {"final_reply": state.get("draft_reply", ""), "safety_notice": notice}

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI

from app.config import settings
from app.agents.prompts import SYSTEM_BASE
from app.agents.state import AgentState


class IntentResult(BaseModel):
    detected_language: Literal["ta", "en", "unknown"] = Field(description="Language used by the citizen")
    intent: str = Field(description="Short intent label such as apply_service, track_service, correction, general_question")
    service_id: str | None = Field(description="Known service identifier, or null")
    scenario: Literal["newborn", "marriage", "other", "unknown"] = Field(
        description="For ration_member_add: newborn child, joining after marriage, another reason, or unknown. Otherwise unknown."
    )
    needs_clarification: bool
    clarification_question: str | None


def get_llm():
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured.")
    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0.2,
    )


def _history_text(history: list[dict[str, str]]) -> str:
    if not history:
        return "No earlier conversation."
    return "\n".join(
        f"{turn.get('role', 'user')}: {turn.get('content', '')[:1000]}"
        for turn in history[-8:]
    )


def understand_request(state: AgentState) -> dict:
    llm = get_llm().with_structured_output(IntentResult)
    prompt = (
        SYSTEM_BASE
        + "\nAnalyse the latest citizen message using the conversation history. Do not answer yet. "
        + "Recognize a service only when reasonably clear. "
        + "Known initial service IDs: pan_new, ration_member_add, aadhaar_guidance, voter_id_guidance, certificate_guidance. "
        + "For ration_member_add, classify the reason as newborn (a child below five), marriage (a member joining after marriage), "
        + "other, or unknown. If the reason is unknown, ask exactly one short clarification question. "
        + "Do not ask for Aadhaar numbers, OTPs, passwords, card numbers, or other identity secrets.\n"
        + f"Requested language: {state.get('requested_language', 'auto')}\n"
        + f"Conversation history:\n{_history_text(state.get('conversation_history', []))}\n"
        + f"Latest citizen message: {state['user_message']}"
    )
    result = llm.invoke(prompt)
    lang = result.detected_language if result.detected_language in ("ta", "en") else "unknown"
    scenario = result.scenario

    needs_clarification = result.needs_clarification
    clarification_question = result.clarification_question
    if result.service_id == "ration_member_add" and scenario == "unknown":
        needs_clarification = True
        clarification_question = (
            "இது புதிதாகப் பிறந்த குழந்தைக்காகவா, அல்லது திருமணத்திற்குப் பிறகு குடும்பத்தில் சேரும் உறுப்பினருக்காகவா?"
            if lang == "ta"
            else "Is this for a newborn child, or for someone joining the family after marriage?"
        )

    return {
        "detected_language": lang,
        "intent": result.intent,
        "service_id": result.service_id,
        "scenario": scenario,
        "needs_clarification": needs_clarification,
        "clarification_question": clarification_question,
    }


def retrieve_guidance(state: AgentState) -> dict:
    if state.get("service_id") != "ration_member_add":
        return {"retrieved_guidance": [], "sources": []}

    catalogue_path = Path(__file__).resolve().parents[1] / "knowledge" / "tn_ration_member_add.json"
    try:
        catalogue = json.loads(catalogue_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"retrieved_guidance": [], "sources": []}

    scenario = state.get("scenario") or "unknown"
    scenario_data = catalogue.get("scenarios", {}).get(scenario)
    guidance = [{"text": catalogue.get("summary", "")}]
    if scenario_data:
        guidance.append({"text": scenario_data.get("guidance", "")})
    if scenario != "unknown":
        guidance.extend({"text": step} for step in catalogue.get("process", []))

    return {
        "retrieved_guidance": [item for item in guidance if item.get("text")],
        "sources": catalogue.get("sources", []),
    }


def compose_response(state: AgentState) -> dict:
    llm = get_llm()
    guidance = state.get("retrieved_guidance", [])
    if state.get("needs_clarification") and state.get("clarification_question"):
        prompt = (
            SYSTEM_BASE
            + "\nAsk only this one clarification question, naturally expressed in the detected language. "
            + "Do not add a document checklist or ask for personal identity details.\n"
            + f"Question: {state['clarification_question']}"
        )
    else:
        prompt = (
            SYSTEM_BASE
            + "\nHelp the citizen with their request in simple language and short numbered steps. "
            + "Use only the source-backed guidance below for specific requirements. "
            + "If it is empty, clearly say current official requirements have not yet been verified; "
            + "do not invent them. Explain that the citizen completes authentication, payment and final submission "
            + "on the official portal. Do not repeat or request sensitive numbers.\n"
            + f"Detected language: {state.get('detected_language', 'unknown')}\n"
            + f"Intent: {state.get('intent', 'unknown')}\n"
            + f"Service: {state.get('service_id')}\n"
            + f"Scenario: {state.get('scenario', 'unknown')}\n"
            + f"Verified guidance: {guidance}\n"
            + f"Conversation history:\n{_history_text(state.get('conversation_history', []))}\n"
            + f"Latest citizen message: {state['user_message']}"
        )
    response = llm.invoke(prompt)
    return {"draft_reply": response.content}


def safety_check(state: AgentState) -> dict:
    notice = (
        "For your safety, do not share OTPs, passwords, PINs, payment details or full identity numbers here. "
        "Complete authentication, payment and final submission yourself on the official government website."
    )
    return {"final_reply": state.get("draft_reply", ""), "safety_notice": notice}

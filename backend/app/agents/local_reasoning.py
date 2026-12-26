"""Catalogue-grounded natural-language understanding using the local Ollama model."""
from app.agents.provider import generate_local_json
from app.database import SessionLocal
from app.catalogue import list_services
from app.config import settings


def understand_with_local_model(state: dict, message: str, fallback_language: str) -> dict | None:
    if settings.app_env.strip().lower() == "production" or settings.llm_provider.lower() != "ollama":
        return None
    history = state.get("conversation_history", [])[-6:]
    prior = state.get("task_context", {}) or {}
    try:
        with SessionLocal() as db:
            services = list_services(db)
    except Exception:
        return None

    # Only published catalogue entries are candidates. The model cannot invent IDs.
    candidates = [
        {
            "service_id": item["service_id"],
            "service_name": item["service_name"],
            "state": item.get("state", ""),
            "summary": item.get("summary", "")[:500],
        }
        for item in services
    ]
    if not candidates:
        return None

    ids = [item["service_id"] for item in candidates]
    schema = {
        "type": "object",
        "properties": {
            "language": {"type": "string", "enum": ["ta", "en"]},
            "intent": {"type": "string", "enum": ["apply_service", "find_service", "check_status", "general_question", "other"]},
            "service_id": {"type": ["string", "null"], "enum": ids + [None]},
            "scenario": {"type": "string", "enum": ["newborn", "marriage", "other", "unknown"]},
            "needs_clarification": {"type": "boolean"},
            "clarification_question": {"type": ["string", "null"]},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        },
        "required": ["language", "intent", "service_id", "scenario", "needs_clarification", "clarification_question", "confidence"],
        "additionalProperties": False,
    }
    prompt = (
        "Understand the citizen's intended government-service goal from conversational Tamil, "
        "Tamil written in Latin letters (Tanglish), or English. Do not rely on exact keyword matches. "
        "Use the conversation history to resolve references such as 'that one', 'my daughter', or 'same application'. "
        "Select a service_id ONLY if one catalogue candidate genuinely matches. Otherwise return null. "
        "Do not invent services. For ration-card member addition, use scenario 'newborn' for a newly born child, "
        "'marriage' for a person joining after marriage, 'other' for another explicit reason, and 'unknown' when unclear. "
        "If one essential detail is missing, ask exactly one short question in the citizen's language. "
        "Never ask for Aadhaar numbers, OTPs, passwords, PINs, or payment credentials. "
        "Do not answer the government question here; classify the goal only.\n\n"
        + f"Requested language: {state.get('requested_language', 'auto')}\n"
        + f"Previous task context: {prior}\n"
        + f"Recent conversation: {history}\n"
        + f"Available service catalogue: {candidates}\n"
        + f"Latest citizen message: {message}"
    )
    result = generate_local_json(prompt, schema)
    if not result:
        return None

    service_id = result.get("service_id")
    if service_id not in ids:
        service_id = None
    try:
        confidence = float(result.get("confidence", 0))
    except (TypeError, ValueError):
        confidence = 0
    if confidence < 0.55:
        service_id = None

    language = result.get("language")
    if state.get("requested_language") in ("ta", "en"):
        language = state["requested_language"]
    if language not in ("ta", "en"):
        language = fallback_language

    scenario = result.get("scenario")
    if scenario not in ("newborn", "marriage", "other", "unknown"):
        scenario = "unknown"
    question = result.get("clarification_question")
    if not isinstance(question, str) or not question.strip():
        question = None
    needs_clarification = bool(result.get("needs_clarification")) and bool(question)

    if service_id == "ration_member_add" and scenario == "unknown":
        needs_clarification = True
        question = (
            "இது புதிதாகப் பிறந்த குழந்தைக்காகவா, திருமணத்திற்குப் பிறகு சேரும் உறுப்பினருக்காகவா, அல்லது வேறு காரணத்திற்காகவா?"
            if language == "ta"
            else "Is this for a newborn child, someone joining after marriage, or another reason?"
        )

    return {
        "detected_language": language,
        "intent": result.get("intent") if result.get("intent") in (
            "apply_service", "find_service", "check_status", "general_question", "other"
        ) else "general_question",
        "service_id": service_id,
        "scenario": scenario,
        "needs_clarification": needs_clarification,
        "clarification_question": question,
        "understanding_source": "local_model",
    }

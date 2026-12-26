from pathlib import Path

from app.agents.prompts import SYSTEM_BASE
from app.agents.provider import generate_local_response
from app.agents.state import AgentState
from app.catalogue import get_service
from app.database import SessionLocal


TAMIL_TRANSLITERATION_HINTS = (
    "pannanum", "venum", "peru", "kudumba", "attai", "serkanum",
    "serkka", "epdi", "epadi", "enakku", "irukku", "illai",
    "pudhu", "kuzhandhai", "ponnu", "paiyan", "thirumanam",
)


def detect_language(message: str, requested: str = "auto") -> str:
    if requested in ("ta", "en"):
        return requested
    if any("\u0B80" <= char <= "\u0BFF" for char in message):
        return "ta"
    lowered = message.lower()
    if any(token in lowered.split() for token in TAMIL_TRANSLITERATION_HINTS):
        return "ta"
    return "en"


def _conversation_context(state: AgentState) -> str:
    history = state.get("conversation_history", [])[-6:]
    previous = " ".join(
        turn.get("content", "")[:500]
        for turn in history
        if turn.get("role") == "user"
    )
    return (previous + " " + state.get("user_message", "")).strip().lower()


def understand_request(state: AgentState) -> dict:
    message = state.get("user_message", "").strip()
    language = detect_language(message, state.get("requested_language", "auto"))
    context = _conversation_context(state)

    ration_terms = (
        "ration", "family card", "smart family card", "tnpds",
        "குடும்ப அட்டை", "குடும்ப அட்ட", "ரேஷன்", "ஸ்மார்ட் கார்டு",
        "kudumba attai", "ration card",
    )
    add_terms = (
        "add", "include", "member", "name", "பெயர்", "சேர்க்க",
        "உறுப்பினர்", "add panna", "serkka", "serkanum",
    )
    is_ration = any(term in context for term in ration_terms)
    wants_add = any(term in context for term in add_terms)

    service_id = "ration_member_add" if is_ration and wants_add else None
    intent = "apply_service" if service_id else ("find_service" if is_ration else "general_question")
    scenario = "unknown"
    if service_id:
        newborn_terms = ("newborn", "new born", "baby", "infant", "பிறந்த", "குழந்தை", "பாப்பா", "kuzhandhai")
        marriage_terms = ("marriage", "married", "wife", "husband", "திருமணம்", "கல்யாணம்", "மனைவி", "கணவர்", "thirumanam")
        other_terms = ("other", "daughter", "son", "sister", "brother", "மகள்", "மகன்", "வேறு", "ponnu", "paiyan")
        if any(term in context for term in newborn_terms):
            scenario = "newborn"
        elif any(term in context for term in marriage_terms):
            scenario = "marriage"
        elif any(term in context for term in other_terms):
            scenario = "other"

    needs_clarification = False
    question = None
    if is_ration and not wants_add:
        needs_clarification = True
        question = (
            "குடும்ப அட்டையில் என்ன செய்ய வேண்டும் — புதிய உறுப்பினரைச் சேர்க்க வேண்டுமா?"
            if language == "ta"
            else "What would you like to do with your family card — are you trying to add a family member?"
        )
    elif service_id and scenario == "unknown":
        needs_clarification = True
        question = (
            "இது புதிதாகப் பிறந்த குழந்தைக்காகவா, திருமணத்திற்குப் பிறகு சேரும் உறுப்பினருக்காகவா, அல்லது வேறு காரணத்திற்காகவா?"
            if language == "ta"
            else "Is this for a newborn child, someone joining after marriage, or another reason?"
        )

    return {
        "detected_language": language,
        "intent": intent,
        "service_id": service_id,
        "scenario": scenario,
        "needs_clarification": needs_clarification,
        "clarification_question": question,
    }


def retrieve_guidance(state: AgentState) -> dict:
    service_id = state.get("service_id")
    if not service_id:
        return {"retrieved_guidance": [], "sources": [], "knowledge_verified": False}

    try:
        with SessionLocal() as db:
            service = get_service(db, service_id)
    except Exception:
        service = None

    if not service:
        return {"retrieved_guidance": [], "sources": [], "knowledge_verified": False}

    if service.get("knowledge_status") != "verified" or service.get("stale"):
        return {
            "retrieved_guidance": [],
            "sources": [],
            "knowledge_verified": False,
            "service_name": service.get("service_name"),
            "service_portal": service.get("portal"),
        }

    scenario = state.get("scenario") or "unknown"
    scenario_data = service.get("scenarios", {}).get(scenario, {})
    guidance = []
    if service.get("summary"):
        guidance.append(service["summary"])
    if scenario_data.get("guidance"):
        guidance.append(scenario_data["guidance"])
    elif scenario_data:
        guidance.append(str(scenario_data))
    for item in service.get("eligibility", []):
        title = item.get("title", "Eligibility")
        description = item.get("description", "")
        guidance.append(f"Eligibility — {title}: {description}".strip())
    for item in service.get("requirements", []):
        applies_to = item.get("applies_to", "")
        if applies_to and scenario != "unknown" and scenario not in applies_to.lower():
            continue
        guidance.append(f"Document — {item.get('title', 'Required document')}: {item.get('description', '')}")
    guidance.extend(service.get("process", []))

    sources = [
        source for source in service.get("sources", [])
        if source.get("verification_status") == "verified"
    ]
    if not sources:
        return {
            "retrieved_guidance": [],
            "sources": [],
            "knowledge_verified": False,
            "service_name": service.get("service_name"),
            "service_portal": service.get("portal"),
        }

    return {
        "retrieved_guidance": [{"text": item} for item in guidance if item],
        "sources": sources,
        "knowledge_verified": True,
        "service_name": service.get("service_name"),
        "service_portal": service.get("portal"),
    }


def _fallback_response(state: AgentState) -> str:
    language = state.get("detected_language", "en")
    if state.get("needs_clarification") and state.get("clarification_question"):
        return state["clarification_question"]

    if state.get("service_id") == "ration_member_add":
        if not state.get("knowledge_verified"):
            if language == "ta":
                return (
                    "நீங்கள் குடும்ப அட்டையில் ஒரு உறுப்பினரைச் சேர்க்க விரும்புகிறீர்கள் என்று புரிகிறது. "
                    "இந்தச் சேவைக்கான ஆவணங்கள் மற்றும் விதிகள் தற்போது மறுஆய்வில் உள்ளன; அதனால் உறுதிப்படுத்தாத பட்டியலைச் சொல்ல மாட்டேன். "
                    "அதிகாரப்பூர்வ TNPDS இணையதளத்தில் தற்போதைய வழிமுறைகளைச் சரிபார்க்கவும்."
                )
            return (
                "It sounds like you want to add a family member to your Tamil Nadu Smart Family Card. "
                "The detailed requirements for this service are still under review, so I won't guess the document list. "
                "Please check the latest instructions on the official TNPDS portal."
            )
        items = [item.get("text", "") for item in state.get("retrieved_guidance", []) if item.get("text")]
        if language == "ta":
            return "உங்கள் கோரிக்கைக்கான சரிபார்க்கப்பட்ட வழிகாட்டல்:\n" + "\n".join(f"{i + 1}. {item}" for i, item in enumerate(items))
        return "Here is the verified guidance for your request:\n" + "\n".join(f"{i + 1}. {item}" for i, item in enumerate(items))

    if language == "ta":
        return (
            "உங்களுக்கு எந்த அரசு சேவை வேண்டும் என்பதை உங்கள் சொந்த வார்த்தைகளில் சொல்லுங்கள். "
            "உதாரணமாக, குடும்ப அட்டையில் பெயர் சேர்ப்பது அல்லது சான்றிதழுக்கு விண்ணப்பிப்பது போன்ற தேவையைச் சொல்லலாம்."
        )
    return (
        "Tell me what you are trying to do in your own words. For example, you can say "
        "that you want to add a name to a family card or apply for a certificate."
    )


def compose_response(state: AgentState) -> dict:
    fallback = _fallback_response(state)
    if state.get("needs_clarification"):
        return {"draft_reply": fallback}

    guidance = "\n".join(
        item.get("text", "") for item in state.get("retrieved_guidance", [])
        if item.get("text")
    )
    if guidance:
        prompt = (
            SYSTEM_BASE
            + "\nAnswer in simple language. Use only the verified facts supplied below. "
            + "Do not add requirements, fees, deadlines or steps that are not present in the supplied facts. "
            + "Ask at most one clarification question if needed.\n"
            + f"Language: {state.get('detected_language', 'en')}\n"
            + f"Verified facts:\n{guidance}\n"
            + f"Citizen request: {state.get('user_message', '')[:1000]}"
        )
        generated = generate_local_response(prompt)
        if generated:
            return {"draft_reply": generated}
    return {"draft_reply": fallback}


def safety_check(state: AgentState) -> dict:
    notice = (
        "பாதுகாப்பிற்காக OTP, கடவுச்சொல், PIN, கட்டண விவரங்கள் அல்லது முழு அடையாள எண்களை இங்கே பகிர வேண்டாம். "
        "அதிகாரப்பூர்வ இணையதளத்தில் நீங்களே சரிபார்த்து இறுதியாகச் சமர்ப்பிக்கவும்."
        if state.get("detected_language") == "ta"
        else
        "For your safety, do not share OTPs, passwords, PINs, payment details or full identity numbers here. "
        "Complete authentication, payment and final submission yourself on the official government website."
    )
    reply = state.get("draft_reply") or _fallback_response(state)
    return {"final_reply": reply, "safety_notice": notice}

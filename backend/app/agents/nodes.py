from app.agents.prompts import SYSTEM_BASE
from app.agents.provider import generate_local_response
from app.agents.local_reasoning import understand_with_local_model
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
    semantic = understand_with_local_model(state, message, language)
    if semantic:
        return semantic
    context = _conversation_context(state)
    prior = state.get("task_context", {}) or {}
    context = (context + " " + str(prior.get("goal", "")) + " " + str(prior.get("service_id", "")) + " " + str(prior.get("scenario", ""))).lower()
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

    prior_service = (state.get("task_context", {}) or {}).get("service_id")
    service_id = "ration_member_add" if is_ration and wants_add else (prior_service if prior_service == "ration_member_add" else None)
    intent = "apply_service" if service_id else ("find_service" if is_ration else "general_question")
    scenario = (state.get("task_context", {}) or {}).get("scenario", "unknown")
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

    # Fresh catalogue guidance can be useful while administrator review is pending.
    # Keep the review state explicit and never mark this content as verified here.
    if service.get("stale"):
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

    all_sources = service.get("sources", [])
    verified = (
        service.get("knowledge_status") == "verified"
        and bool(all_sources)
        and all(source.get("verification_status") == "verified" for source in all_sources)
    )
    # For a verified entry, expose only sources individually marked verified.
    # For a review-pending entry, expose its official-source references as provisional.
    sources = (
        [source for source in all_sources if source.get("verification_status") == "verified"]
        if service.get("knowledge_status") == "verified"
        else all_sources
    )
    return {
        "retrieved_guidance": [{"text": item} for item in guidance if item],
        "sources": sources,
        "knowledge_verified": verified,
        "service_name": service.get("service_name"),
        "service_portal": service.get("portal"),
    }


def _fallback_response(state: AgentState) -> str:
    language = state.get("detected_language", "en")
    if state.get("needs_clarification") and state.get("clarification_question"):
        return state["clarification_question"]

    if state.get("service_id") == "ration_member_add":
        items = [item.get("text", "") for item in state.get("retrieved_guidance", []) if item.get("text")]
        if not state.get("knowledge_verified") and items:
            if language == "ta" and state.get("scenario") == "marriage":
                return (
                    "திருமணத்திற்குப் பிறகு குடும்ப அட்டையில் உங்கள் மகளின் பெயரைச் சேர்க்க, "
                    "தமிழ்நாடு அரசின் 2026–27 கொள்கைக் குறிப்பில் கூறப்பட்டுள்ளபடி இவற்றைத் தயாராக வைத்துக்கொள்ளுங்கள்:\\n"
                    "1. திருமணச் சான்றிதழ்.\\n"
                    "2. சேர்க்கப்பட வேண்டிய உறுப்பினரின் ஆதார் விவரங்கள். முழு ஆதார் எண்ணை இங்கே பகிர வேண்டாம்.\\n"
                    "3. ஏற்கனவே உள்ள ஸ்மார்ட் குடும்ப அட்டை மற்றும் அதனுடன் பதிவு செய்யப்பட்ட கைபேசி.\\n\\n"
                    "விண்ணப்பத்தை அந்தக் குடும்ப அட்டையின் குடும்பத் தலைவர் சமர்ப்பிக்க வேண்டும். "
                    "TNPDS-ல் Smart Card Related Services → Add Member என்பதைத் தேர்ந்தெடுத்து, "
                    "கேட்கப்படும் விவரங்களை நிரப்பி, திருமணச் சான்றிதழ் மற்றும் ஆதார் ஆவணத்தைப் பதிவேற்றவும். "
                    "விவரங்களைச் சரிபார்த்து நீங்களே சமர்ப்பிக்கவும். கிடைக்கும் விண்ணப்பக் குறிப்பு எண்ணைச் சேமித்து, "
                    "Card Related Service Request Status பகுதியில் நிலையைப் பார்க்கவும்.\\n\\n"
                    "குறிப்பு: இந்த வழிகாட்டல் அரசின் 2026–27 கொள்கைக் குறிப்பை அடிப்படையாகக் கொண்டது; "
                    "Makkal Thunai நிர்வாகியின் இறுதி மதிப்பாய்வு இன்னும் நிலுவையில் உள்ளது. "
                    "படிவம் கேட்கும் ஆவணங்களே இறுதியானவை."
                )
            prefix = ("உங்கள் கோரிக்கைக்கான வழிகாட்டல்:" if language == "ta" else
                      "Here is a practical way to proceed based on the available government guidance:")
            review = ("இந்தத் தகவல் நிர்வாக மதிப்பாய்வில் உள்ளது; சமர்ப்பிக்கும் முன் படிவத்தில் காட்டப்படும் "
                      "ஆவணத் தேவைகளைச் சரிபார்க்கவும்." if language == "ta" else
                      "Review note: this catalogue entry is awaiting final administrator review. "
                      "Treat the live form's document requirements as final before submitting.")
            return prefix + "\n" + "\n".join(
                f"{i + 1}. {item}" for i, item in enumerate(items)
            ) + "\n\n" + review
        if not state.get("knowledge_verified"):
            if language == "ta":
                return "இந்தச் சேவைக்கான தற்போதைய வழிகாட்டல் இன்னும் மதிப்பாய்வில் உள்ளது. தவறான தகவலைக் கூறாமல் இருக்கிறேன்."
            return "The current guidance for this service is still under review. I don't want to give you incorrect requirements."
        prefix = "உங்கள் கோரிக்கைக்கான வழிகாட்டல்:" if language == "ta" else "Here is the guidance for your request:"
        return prefix + "\\n" + "\\n".join(f"{i + 1}. {item}" for i, item in enumerate(items))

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
    history = state.get("conversation_history", [])[-6:]
    history_text = "\n".join(
        f"{turn.get('role', 'user')}: {str(turn.get('content', ''))[:500]}"
        for turn in history
        if turn.get("role") in ("user", "assistant")
    )
    prompt = (
        SYSTEM_BASE
        + "\nUnderstand the citizen's actual goal, not just matching keywords. Respond naturally in simple language and ask at most one useful follow-up question. "
        + "The official facts below are the ONLY source for specific government eligibility, documents, fees, deadlines and application steps. "
        + "If no verified facts are supplied, do not guess those details; explain that the service information is not yet verified and ask what they need next.\n"
        + f"Language: {state.get('detected_language', 'en')}\n"
        + f"Verified service facts (may be empty):\n{guidance or 'NONE'}\n"
        + f"Recent conversation:\n{history_text or 'No earlier turns supplied.'}\n"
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


def plan_task(state: AgentState) -> dict:
    """Turn the citizen's intent into an explicit, resumable work plan."""
    if state.get("needs_clarification"):
        plan = [{"id": "clarify_goal", "label": "Clarify the citizen's goal", "status": "waiting_for_user"}]
        return {"task_plan": plan, "task_status": "waiting_for_user", "current_step": "clarify_goal"}

    service_id = state.get("service_id")
    if not service_id:
        plan = [{"id": "identify_service", "label": "Identify the right government service", "status": "in_progress"}]
        return {"task_plan": plan, "task_status": "in_progress", "current_step": "identify_service"}

    plan = [
        {"id": "identify_service", "label": "Identify the government service", "status": "completed"},
        {"id": "verify_guidance", "label": "Retrieve service guidance and official references", "status": "in_progress"},
        {"id": "check_eligibility", "label": "Check eligibility and missing details", "status": "pending"},
        {"id": "prepare_documents", "label": "Prepare a document checklist", "status": "pending"},
        {"id": "guide_application", "label": "Guide the citizen through the application", "status": "pending"},
        {"id": "track_application", "label": "Track the application using its reference number", "status": "pending"},
    ]
    previous_steps = {
        step.get("id"): step
        for step in (state.get("task_context", {}) or {}).get("plan", [])
        if isinstance(step, dict)
    }
    for step in plan:
        previous = previous_steps.get(step["id"], {})
        if previous.get("status") == "completed":
            step["status"] = "completed"
    current = next((step["id"] for step in plan if step["status"] not in ("completed", "pending")), "verify_guidance")
    return {
        "task_plan": plan,
        "task_status": "in_progress",
        "current_step": current,
    }


def execute_task_tools(state: AgentState) -> dict:
    """Execute deterministic, auditable tools selected by the task plan."""
    guidance = state.get("retrieved_guidance", [])
    sources = state.get("sources", [])
    checklist = [
        item.get("text", "")
        for item in guidance
        if item.get("text", "").lower().startswith("document")
    ]
    process = [
        item.get("text", "")
        for item in guidance
        if item.get("text", "").strip()
        and not item.get("text", "").lower().startswith(("document", "eligibility"))
    ]
    results = {
        "service_lookup": {"service_id": state.get("service_id"), "service_name": state.get("service_name")},
        "source_review": {
            "knowledge_verified": bool(state.get("knowledge_verified")),
            "source_count": len(sources),
            "sources": sources,
        },
        "document_checklist": checklist,
        "application_guidance": process,
        "human_approval_required": ["OTP", "CAPTCHA", "payment", "declaration", "final_submission"],
    }
    plan = state.get("task_plan", [])
    if plan and not state.get("needs_clarification"):
        for step in plan:
            if step["id"] == "verify_guidance":
                step["status"] = "completed" if guidance else "needs_information"
            elif step["id"] == "check_eligibility":
                step["status"] = "ready" if guidance else "blocked"
            elif step["id"] in ("prepare_documents", "guide_application", "track_application"):
                step["status"] = "pending"
    next_step = (
        "Review the document checklist and answer the next eligibility question."
        if checklist else
        "Provide the missing detail so the service guidance can be completed."
    )
    return {
        "tool_results": results,
        "task_plan": plan,
        "current_step": "check_eligibility" if guidance else state.get("current_step"),
        "next_step": next_step,
    }

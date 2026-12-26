from app.agents.nodes import compose_response, detect_language, execute_task_tools, plan_task, retrieve_guidance, understand_request
from app.agents.provider import _is_loopback_url
from app.config import settings


def test_detects_tamil_script():
    assert detect_language("என் குடும்ப அட்டையில் பெயர் சேர்க்க வேண்டும்") == "ta"


def test_detects_everyday_tamil_transliteration():
    assert detect_language("ration card la ponnu peru add pannanum") == "ta"


def test_understands_ration_member_add_in_tamil():
    result = understand_request({
        "user_message": "என் குடும்ப அட்டையில் மகள் பெயர் சேர்க்க வேண்டும்",
        "requested_language": "auto",
        "conversation_history": [],
    })
    assert result["service_id"] == "ration_member_add"
    assert result["scenario"] == "other"
    assert result["detected_language"] == "ta"


def test_asks_one_question_when_reason_is_unclear():
    result = understand_request({
        "user_message": "I need to add a name to my ration card",
        "requested_language": "auto",
        "conversation_history": [],
    })
    assert result["needs_clarification"] is True
    assert result["clarification_question"]
    assert result["scenario"] == "unknown"


def test_fallback_does_not_invent_unverified_documents(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "none")
    state = {
        "user_message": "Add my daughter to ration card",
        "detected_language": "en",
        "service_id": "ration_member_add",
        "scenario": "other",
        "knowledge_verified": False,
        "retrieved_guidance": [],
        "needs_clarification": False,
    }
    result = compose_response(state)
    assert "under review" in result["draft_reply"]
    assert "birth certificate" not in result["draft_reply"].lower()


def test_retrieval_rejects_review_required_knowledge(monkeypatch):
    import app.agents.nodes as nodes

    class FakeSession:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    monkeypatch.setattr(nodes, "SessionLocal", FakeSession)
    monkeypatch.setattr(nodes, "get_service", lambda _db, _service_id: {
        "knowledge_status": "review_required",
        "stale": False,
        "service_name": "Ration card member addition",
        "portal": "https://www.tnpds.gov.in/",
        "sources": [],
    })
    result = retrieve_guidance({"service_id": "ration_member_add"})
    assert result["knowledge_verified"] is False
    assert result["retrieved_guidance"] == []
    assert result["sources"] == []


def test_retrieval_returns_only_published_verified_sources(monkeypatch):
    import app.agents.nodes as nodes

    class FakeSession:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    monkeypatch.setattr(nodes, "SessionLocal", FakeSession)
    monkeypatch.setattr(nodes, "get_service", lambda _db, _service_id: {
        "knowledge_status": "verified",
        "stale": False,
        "service_name": "Ration card member addition",
        "portal": "https://www.tnpds.gov.in/",
        "summary": "A verified service summary.",
        "scenarios": {"newborn": {"guidance": "Use the current portal instructions."}},
        "eligibility": [{"title": "Existing card", "description": "An existing card is required."}],
        "requirements": [{"title": "Birth record", "description": "Check accepted formats.", "applies_to": "Newborn / child below five years"}],
        "process": ["Open the official portal."],
        "sources": [
            {"title": "Verified source", "url": "https://example.gov.in/", "verification_status": "verified"},
            {"title": "Unverified source", "url": "https://example.gov.in/other", "verification_status": "review_required"},
        ],
    })
    result = retrieve_guidance({"service_id": "ration_member_add", "scenario": "newborn"})
    # A service cannot be treated as fully verified when one attached source is pending review.
    assert result["knowledge_verified"] is False
    assert len(result["sources"]) == 1
    assert result["sources"][0]["title"] == "Verified source"
    assert any("Birth record" in item["text"] for item in result["retrieved_guidance"])


def test_local_provider_accepts_only_loopback_urls():
    assert _is_loopback_url("http://127.0.0.1:11434")
    assert _is_loopback_url("http://localhost:11434")
    assert not _is_loopback_url("https://example.com")
    assert not _is_loopback_url("http://192.0.2.10:11434")


def test_local_provider_is_disabled_in_production(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    from app.agents.provider import generate_local_response
    assert generate_local_response("hello") is None



def test_agent_creates_a_multi_step_task_plan():
    understood = understand_request({
        "user_message": "I want to add my daughter to my ration card after marriage",
        "requested_language": "en",
        "conversation_history": [],
    })
    planned = plan_task(understood)
    assert planned["task_status"] == "in_progress"
    assert [step["id"] for step in planned["task_plan"]] == [
        "identify_service", "verify_guidance", "check_eligibility",
        "prepare_documents", "guide_application", "track_application",
    ]


def test_agent_waits_for_one_clarification_before_proceeding():
    understood = understand_request({
        "user_message": "I need to add a family member to my ration card",
        "requested_language": "en",
        "conversation_history": [],
    })
    planned = plan_task(understood)
    assert planned["task_status"] == "waiting_for_user"
    assert planned["current_step"] == "clarify_goal"


def test_task_tool_executor_reports_human_approval_boundaries():
    result = execute_task_tools({
        "service_id": "ration_member_add",
        "service_name": "Ration card member addition",
        "retrieved_guidance": [
            {"text": "Document — Marriage certificate: Required for this scenario."},
            {"text": "Open the official portal and review the application."},
        ],
        "sources": [{"title": "Official source", "url": "https://example.gov.in"}],
        "knowledge_verified": False,
        "task_plan": [
            {"id": "verify_guidance", "label": "Verify", "status": "in_progress"},
            {"id": "check_eligibility", "label": "Eligibility", "status": "pending"},
        ],
    })
    assert result["tool_results"]["document_checklist"]
    assert "OTP" in result["tool_results"]["human_approval_required"]
    assert result["current_step"] == "check_eligibility"

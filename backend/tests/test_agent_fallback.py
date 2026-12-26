from app.agents.nodes import compose_response, detect_language, understand_request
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

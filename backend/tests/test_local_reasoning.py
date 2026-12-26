from app.agents.local_reasoning import understand_with_local_model
from app.config import settings


def test_local_understanding_is_skipped_when_provider_disabled(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "none")
    result = understand_with_local_model({}, "I need help", "en")
    assert result is None


def test_local_understanding_maps_paraphrase_to_catalogue_service(monkeypatch):
    import app.agents.local_reasoning as reasoning

    class FakeSession:
        def __enter__(self):
            return self
        def __exit__(self, *_):
            return False

    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(reasoning, "SessionLocal", FakeSession)
    monkeypatch.setattr(reasoning, "list_services", lambda _db: [
        {
            "service_id": "ration_member_add",
            "service_name": "Add a family member to a Tamil Nadu Smart Family Card",
            "state": "Tamil Nadu",
            "summary": "Add a family member to an existing card.",
        }
    ])
    monkeypatch.setattr(reasoning, "generate_local_json", lambda _prompt, _schema: {
        "language": "en",
        "intent": "apply_service",
        "service_id": "ration_member_add",
        "scenario": "marriage",
        "needs_clarification": False,
        "clarification_question": None,
        "confidence": 0.94,
    })
    result = understand_with_local_model(
        {"requested_language": "auto", "conversation_history": []},
        "My daughter got married and needs to join our family card",
        "en",
    )
    assert result["service_id"] == "ration_member_add"
    assert result["scenario"] == "marriage"
    assert result["understanding_source"] == "local_model"


def test_local_understanding_rejects_model_service_ids_not_in_catalogue(monkeypatch):
    import app.agents.local_reasoning as reasoning

    class FakeSession:
        def __enter__(self):
            return self
        def __exit__(self, *_):
            return False

    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(reasoning, "SessionLocal", FakeSession)
    monkeypatch.setattr(reasoning, "list_services", lambda _db: [
        {"service_id": "tn_income_certificate", "service_name": "Income Certificate", "state": "Tamil Nadu", "summary": ""}
    ])
    monkeypatch.setattr(reasoning, "generate_local_json", lambda _prompt, _schema: {
        "language": "en",
        "intent": "apply_service",
        "service_id": "made_up_service",
        "scenario": "unknown",
        "needs_clarification": False,
        "clarification_question": None,
        "confidence": 0.99,
    })
    result = understand_with_local_model(
        {"requested_language": "auto"},
        "I need a service",
        "en",
    )
    assert result["service_id"] is None
    assert result["intent"] == "apply_service"


def test_local_understanding_asks_one_scenario_question(monkeypatch):
    import app.agents.local_reasoning as reasoning

    class FakeSession:
        def __enter__(self):
            return self
        def __exit__(self, *_):
            return False

    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(reasoning, "SessionLocal", FakeSession)
    monkeypatch.setattr(reasoning, "list_services", lambda _db: [
        {"service_id": "ration_member_add", "service_name": "Family card member addition", "state": "Tamil Nadu", "summary": ""}
    ])
    monkeypatch.setattr(reasoning, "generate_local_json", lambda _prompt, _schema: {
        "language": "ta",
        "intent": "apply_service",
        "service_id": "ration_member_add",
        "scenario": "unknown",
        "needs_clarification": False,
        "clarification_question": None,
        "confidence": 0.9,
    })
    result = understand_with_local_model(
        {"requested_language": "auto"},
        "என் குடும்ப அட்டையில் ஒருவரை சேர்க்க வேண்டும்",
        "ta",
    )
    assert result["needs_clarification"] is True
    assert result["clarification_question"]

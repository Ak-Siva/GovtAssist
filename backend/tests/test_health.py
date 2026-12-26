import json
from pathlib import Path

from fastapi.testclient import TestClient

import app.main as main
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_chat_returns_grounded_response_and_safety_notice(monkeypatch):
    captured = {}
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from app.database import Base

    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=test_engine)
    TestSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(main, "SessionLocal", TestSession)

    def fake_invoke(state):
        captured.update(state)
        return {
            "final_reply": "Please choose the reason for adding the family member.",
            "detected_language": "en",
            "service_id": "ration_member_add",
            "sources": [
                {
                    "title": "Tamil Nadu government service information",
                    "url": "https://coimbatore.nic.in/service/public-distribution-system-services/",
                }
            ],
            "safety_notice": "Do not share OTPs or passwords in chat.",
        }

    monkeypatch.setattr(main.agent_graph, "invoke", fake_invoke)
    response = client.post(
        "/api/chat",
        json={
            "message": "I want to add my daughter to my ration card",
            "language": "en",
            "session_id": "test-session",
            "history": [{"role": "user", "content": "Hello"}],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["service_id"] == "ration_member_add"
    assert body["sources"][0]["url"].startswith("https://")
    assert body["safety_notice"]
    assert captured["conversation_history"][0]["content"] == "Hello"


def test_chat_rejects_empty_message():
    response = client.post("/api/chat", json={"message": " "})
    assert response.status_code == 422


def test_ration_knowledge_catalogue_has_sources_and_scenarios():
    catalogue_path = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "knowledge"
        / "tn_ration_member_add.json"
    )
    catalogue = json.loads(catalogue_path.read_text(encoding="utf-8"))

    assert catalogue["service_id"] == "ration_member_add"
    assert {"newborn", "marriage", "other"}.issubset(catalogue["scenarios"])
    assert catalogue["sources"]
    assert all(source["url"].startswith("https://") for source in catalogue["sources"])

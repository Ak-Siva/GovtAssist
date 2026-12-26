import json

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, normalize_database_url
from app.main import app
from app.catalogue import seed_catalogue
from app.models import Service
from app.config import settings

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


def setup_function():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_db
    db = TestingSession()
    try:
        seed_catalogue(db)
    finally:
        db.close()


def teardown_function():
    app.dependency_overrides.clear()


def test_catalogue_lists_seeded_tamil_nadu_service():
    response = TestClient(app).get("/api/services?state=Tamil%20Nadu")
    assert response.status_code == 200
    payload = response.json()
    assert any(item["service_id"] == "ration_member_add" for item in payload["items"])


def test_service_detail_includes_sources_and_process():
    response = TestClient(app).get("/api/services/ration_member_add")
    assert response.status_code == 200
    body = response.json()
    assert body["sources"]
    assert body["process"]
    assert body["portal"].startswith("https://")


def test_unknown_service_returns_404():
    response = TestClient(app).get("/api/services/not-a-service")
    assert response.status_code == 404


def test_search_filters_catalogue():
    response = TestClient(app).get("/api/services?q=ration")
    assert response.status_code == 200
    assert response.json()["total"] >= 1

def test_detail_includes_eligibility_documents_and_review_state():
    response = TestClient(app).get("/api/services/ration_member_add")
    assert response.status_code == 200
    body = response.json()
    assert body["eligibility"]
    assert body["requirements"]
    assert body["knowledge_status"] == "review_required"


def test_version_history_is_available():
    response = TestClient(app).get("/api/services/ration_member_add/versions")
    assert response.status_code == 200
    assert response.json()["items"][0]["version"] == 1


def test_admin_publish_requires_authentication():
    payload = {
        "service_name": "A valid service title",
        "state": "Tamil Nadu",
        "summary": "A sufficiently detailed description for validation.",
        "portal": "https://www.tnpds.gov.in/pages/home",
        "sources": [{
            "title": "Official source",
            "url": "https://cuddalore.nic.in/",
            "verification_status": "verified",
            "verified_by": "reviewer",
            "verified_at": "2026-12-26"
        }]
    }
    response = TestClient(app).post("/api/admin/services/ration_member_add/publish", json=payload)
    assert response.status_code == 401


def test_postgres_connection_url_uses_psycopg_three():
    assert normalize_database_url("postgresql://user:pass@host/db") == "postgresql+psycopg://user:pass@host/db"
    assert normalize_database_url("postgres://user:pass@host/db") == "postgresql+psycopg://user:pass@host/db"


def test_admin_can_publish_verified_government_sources(monkeypatch):
    monkeypatch.setattr(settings, "admin_username", "reviewer")
    monkeypatch.setattr(settings, "admin_password", "test-password")
    monkeypatch.setattr(settings, "admin_token_secret", "a-test-secret-that-is-at-least-32-characters-long")
    client = TestClient(app)
    login = client.post("/api/admin/login", json={"username": "reviewer", "password": "test-password"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    payload = {
        "service_name": "Tamil Nadu Smart Family Card — Add Member",
        "state": "Tamil Nadu",
        "summary": "A reviewed guide for adding an eligible member to an existing family card.",
        "portal": "https://www.tnpds.gov.in/pages/home",
        "eligibility": [{"title": "Existing card", "description": "An existing Smart Family Card is required."}],
        "requirements": [{"title": "Identity document", "description": "Use the document specified by the portal."}],
        "scenarios": {},
        "process": ["Open the official portal and follow its instructions."],
        "sources": [{
            "title": "Tamil Nadu Government service page",
            "url": "https://cuddalore.nic.in/service/public-distribution-system/",
            "verification_status": "verified",
            "verified_by": "reviewer",
            "verified_at": "2026-12-26"
        }]
    }
    published = client.post("/api/admin/services/ration_member_add/publish", json=payload, headers={"Authorization": "Bearer " + token})
    assert published.status_code == 200
    assert published.json()["version"] == 2
    detail = client.get("/api/services/ration_member_add").json()
    assert detail["knowledge_status"] == "verified"
    assert detail["current_version"] == 2

def test_additional_revenue_services_are_discoverable_but_unverified():
    response = TestClient(app).get("/api/services?state=Tamil%20Nadu")
    assert response.status_code == 200
    items = {item["service_id"]: item for item in response.json()["items"]}

    for service_id in (
        "tn_community_certificate",
        "tn_income_certificate",
        "tn_nativity_certificate",
    ):
        assert service_id in items
        assert items[service_id]["knowledge_status"] == "review_required"
        assert items[service_id]["requirements"] == []
        assert items[service_id]["eligibility"] == []
        assert items[service_id]["sources"]


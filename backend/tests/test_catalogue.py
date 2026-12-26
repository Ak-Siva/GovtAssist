import json

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.catalogue import seed_catalogue
from app.models import Service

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

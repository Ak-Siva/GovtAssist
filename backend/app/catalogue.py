import json
from datetime import date
from pathlib import Path

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Service, ServiceVersion

KNOWLEDGE_DIR = Path(__file__).resolve().parent / "knowledge"


def _load_seed_documents() -> list[dict]:
    documents = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.json")):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
            if all(key in item for key in ("service_id", "service_name", "state", "portal", "sources")):
                documents.append(item)
        except (OSError, json.JSONDecodeError):
            continue
    return documents


def seed_catalogue(db: Session) -> int:
    """Insert new seed entries without overwriting reviewed database content."""
    inserted = 0
    for item in _load_seed_documents():
        if db.get(Service, item["service_id"]):
            continue
        snapshot = {
            "service_name": item["service_name"], "state": item["state"],
            "summary": item.get("summary", ""), "portal": item["portal"],
            "eligibility": item.get("eligibility", []), "requirements": item.get("requirements", []),
            "scenarios": item.get("scenarios", {}), "process": item.get("process", []),
            "sources": item.get("sources", []),
        }
        db.add(Service(
            service_id=item["service_id"], service_name=item["service_name"],
            state=item["state"], summary=item.get("summary", ""),
            portal_url=item["portal"], status="published",
            last_verified=item.get("last_verified"),
            eligibility_json=json.dumps(item.get("eligibility", []), ensure_ascii=False),
            requirements_json=json.dumps(item.get("requirements", []), ensure_ascii=False),
            scenarios_json=json.dumps(item.get("scenarios", {}), ensure_ascii=False),
            process_json=json.dumps(item.get("process", []), ensure_ascii=False),
            sources_json=json.dumps(item.get("sources", []), ensure_ascii=False),
        ))
        db.flush()
        db.add(ServiceVersion(service_id=item["service_id"], version=1, content_json=json.dumps(snapshot, ensure_ascii=False), published_by="seed-import"))
        inserted += 1
    if inserted:
        db.commit()
    return inserted


def service_to_dict(service: Service) -> dict:
    sources = json.loads(service.sources_json or "[]")
    verified_sources = all(source.get("verification_status") == "verified" for source in sources) if sources else False
    stale = True
    if service.last_verified:
        try:
            stale = (date.today() - date.fromisoformat(service.last_verified[:10])).days > 90
        except ValueError:
            stale = True
    return {
        "service_id": service.service_id, "service_name": service.service_name,
        "state": service.state, "summary": service.summary, "portal": service.portal_url,
        "status": service.status, "last_verified": service.last_verified,
        "knowledge_status": "verified" if verified_sources and not stale else "review_required",
        "stale": stale,
        "eligibility": json.loads(service.eligibility_json or "[]"),
        "requirements": json.loads(service.requirements_json or "[]"),
        "scenarios": json.loads(service.scenarios_json or "{}"),
        "process": json.loads(service.process_json or "[]"),
        "sources": sources,
    }


def list_services(db: Session, state: str | None = None, query: str | None = None) -> list[dict]:
    statement = select(Service).where(Service.status == "published")
    if state:
        statement = statement.where(Service.state.ilike(state.strip()))
    if query:
        term = f"%{query.strip()}%"
        statement = statement.where(or_(Service.service_name.ilike(term), Service.summary.ilike(term), Service.state.ilike(term), Service.service_id.ilike(term)))
    statement = statement.order_by(Service.state, Service.service_name)
    return [service_to_dict(item) for item in db.scalars(statement).all()]


def get_service(db: Session, service_id: str) -> dict | None:
    item = db.get(Service, service_id)
    if item is None or item.status != "published":
        return None
    result = service_to_dict(item)
    latest = db.scalar(select(ServiceVersion).where(ServiceVersion.service_id == service_id).order_by(ServiceVersion.version.desc()).limit(1))
    result["current_version"] = latest.version if latest else 1
    return result

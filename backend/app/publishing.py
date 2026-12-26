import json
from datetime import date, datetime, timezone
from urllib.parse import urlparse

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import AdminAuditLog, Service, ServiceVersion, SourceRecord


def _official_https_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    return parsed.scheme == "https" and bool(host) and (host.endswith(".gov.in") or host == "gov.in" or host.endswith(".nic.in") or host == "nic.in")


def publish_service(db: Session, service_id: str, payload: dict, actor: str) -> dict:
    service = db.get(Service, service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="Service not found. Create a catalogue entry through a reviewed migration first.")
    if not _official_https_url(payload.get("portal", "")):
        raise HTTPException(status_code=422, detail="The service portal must use an official HTTPS government or NIC domain.")

    sources = payload.get("sources", [])
    if not sources:
        raise HTTPException(status_code=422, detail="At least one official source is required.")
    today = date.today()
    for source in sources:
        if not _official_https_url(source.get("url", "")):
            raise HTTPException(status_code=422, detail="Only HTTPS sources on government or NIC domains can be published.")
        if source.get("verification_status") != "verified" or source.get("verified_by") != actor or not source.get("verified_at"):
            raise HTTPException(status_code=422, detail="Every source must be manually verified by the signed-in admin with a verification date.")
        try:
            verified_date = date.fromisoformat(source["verified_at"][:10])
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="Source verification dates must use YYYY-MM-DD.") from exc
        if verified_date > today:
            raise HTTPException(status_code=422, detail="A source verification date cannot be in the future.")

    now = datetime.now(timezone.utc)
    version_number = (db.query(ServiceVersion).filter_by(service_id=service_id).count() or 0) + 1
    service.service_name = payload["service_name"]
    service.state = payload["state"]
    service.summary = payload["summary"]
    service.portal_url = payload["portal"]
    service.status = "published"
    service.last_verified = now.date().isoformat()
    service.eligibility_json = json.dumps(payload.get("eligibility", []), ensure_ascii=False)
    service.requirements_json = json.dumps(payload.get("requirements", []), ensure_ascii=False)
    service.scenarios_json = json.dumps(payload.get("scenarios", {}), ensure_ascii=False)
    service.process_json = json.dumps(payload.get("process", []), ensure_ascii=False)
    service.sources_json = json.dumps(sources, ensure_ascii=False)

    snapshot = {
        "service_name": service.service_name, "state": service.state, "summary": service.summary,
        "portal": service.portal_url, "eligibility": payload.get("eligibility", []),
        "requirements": payload.get("requirements", []), "scenarios": payload.get("scenarios", {}),
        "process": payload.get("process", []), "sources": sources,
    }
    db.add(ServiceVersion(service_id=service_id, version=version_number, content_json=json.dumps(snapshot, ensure_ascii=False), published_by=actor))
    for source in sources:
        db.add(SourceRecord(service_id=service_id, version=version_number, title=source["title"], url=source["url"], verification_status="verified", verified_by=source["verified_by"], verified_at=source["verified_at"], checked_at=now))
    db.add(AdminAuditLog(actor=actor, action="publish_service", resource_id=service_id, details_json=json.dumps({"version": version_number}, ensure_ascii=False)))
    db.commit()
    return {"service_id": service_id, "version": version_number, "status": "published", "published_at": now.isoformat()}

from contextlib import asynccontextmanager
import hmac
import json
import uuid

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal, get_db
from app import models  # noqa: F401
from app.catalogue import get_service, list_services, seed_catalogue
from app.admin_auth import issue_token, require_admin
from app.publishing import publish_service
from app.models import AgentTask, ServiceVersion
from app.schemas import ChatRequest, ChatResponse
from app.agents.graph import agent_graph


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Schema is migrated before deployment; seed import is insert-only.
    with SessionLocal() as db:
        seed_catalogue(db)
    yield


app = FastAPI(title="Makkal Thunai API", description="Secure, human-in-the-loop government-services assistance", version="0.4.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type", "Authorization"])


class AdminLogin(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)


class SourceInput(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    url: str = Field(min_length=1, max_length=1000)
    verification_status: str
    verified_by: str = Field(min_length=1, max_length=120)
    verified_at: str = Field(min_length=10, max_length=40)


class PublishServiceInput(BaseModel):
    service_name: str = Field(min_length=3, max_length=250)
    state: str = Field(min_length=2, max_length=100)
    summary: str = Field(min_length=10, max_length=5000)
    portal: str = Field(min_length=8, max_length=1000)
    eligibility: list[dict] = Field(default_factory=list, max_length=50)
    requirements: list[dict] = Field(default_factory=list, max_length=100)
    scenarios: dict = Field(default_factory=dict)
    process: list[str] = Field(default_factory=list, max_length=100)
    sources: list[SourceInput] = Field(min_length=1, max_length=20)


@app.get("/health")
def health():
    return {"status": "ok", "service": "makkal-thunai-api", "version": "0.4.0"}


@app.get("/api/services")
def services(state: str | None = Query(default=None, max_length=100), q: str | None = Query(default=None, max_length=120), db: Session = Depends(get_db)):
    items = list_services(db, state=state, query=q)
    return {"total": len(items), "items": items}


@app.get("/api/services/{service_id}")
def service_detail(service_id: str, db: Session = Depends(get_db)):
    item = get_service(db, service_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Service not found")
    return item


@app.get("/api/services/{service_id}/versions")
def service_versions(service_id: str, db: Session = Depends(get_db)):
    if get_service(db, service_id) is None:
        raise HTTPException(status_code=404, detail="Service not found")
    versions = db.scalars(select(ServiceVersion).where(ServiceVersion.service_id == service_id).order_by(ServiceVersion.version.desc())).all()
    return {"items": [{"version": item.version, "published_by": item.published_by, "published_at": item.published_at.isoformat()} for item in versions]}


@app.post("/api/admin/login")
def admin_login(request: AdminLogin):
    if not settings.admin_username or not settings.admin_password or len(settings.admin_token_secret) < 32:
        raise HTTPException(status_code=503, detail="Admin publishing is not configured by the platform administrator.")
    valid_user = hmac.compare_digest(request.username, settings.admin_username)
    valid_password = hmac.compare_digest(request.password, settings.admin_password)
    if not (valid_user and valid_password):
        raise HTTPException(status_code=401, detail="Invalid admin credentials.")
    return {"access_token": issue_token(request.username), "token_type": "bearer", "expires_in": 1800}


@app.post("/api/admin/services/{service_id}/publish")
def admin_publish(service_id: str, request: PublishServiceInput, actor: str = Depends(require_admin), db: Session = Depends(get_db)):
    return publish_service(db, service_id, request.model_dump(), actor)


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())
    try:
        with SessionLocal() as db:
            saved_task = db.get(AgentTask, session_id)
            prior_context = json.loads(saved_task.context_json) if saved_task and saved_task.context_json else {}
            if saved_task and saved_task.plan_json:
                prior_context["plan"] = json.loads(saved_task.plan_json)
            result = agent_graph.invoke({
                "user_message": request.message,
                "requested_language": request.language,
                "conversation_history": [turn.model_dump() for turn in request.history],
                "session_id": session_id,
                "task_context": prior_context,
            })
            context = {
                "service_id": result.get("service_id") or prior_context.get("service_id"),
                "scenario": result.get("scenario") or prior_context.get("scenario"),
                "goal": prior_context.get("goal") or request.message,
            }
            if saved_task is None:
                saved_task = AgentTask(
                    session_id=session_id,
                    goal=context["goal"],
                    service_id=context["service_id"],
                    status=result.get("task_status", "in_progress"),
                    current_step=result.get("current_step"),
                    plan_json=json.dumps(result.get("task_plan", []), ensure_ascii=False),
                    context_json=json.dumps(context, ensure_ascii=False),
                )
                db.add(saved_task)
            else:
                saved_task.service_id = context["service_id"]
                saved_task.status = result.get("task_status", saved_task.status)
                saved_task.current_step = result.get("current_step", saved_task.current_step)
                saved_task.plan_json = json.dumps(result.get("task_plan", []), ensure_ascii=False)
                saved_task.context_json = json.dumps(context, ensure_ascii=False)
            db.commit()
        return ChatResponse(
            session_id=session_id,
            reply=result.get("final_reply", "மன்னிக்கவும். மீண்டும் முயற்சிக்கவும்."),
            detected_language=result.get("detected_language", "unknown"),
            service_id=result.get("service_id"),
            task_status=result.get("task_status", "in_progress"),
            task_plan=result.get("task_plan", []),
            current_step=result.get("current_step"),
            next_step=result.get("next_step"),
            sources=result.get("sources", []),
            safety_notice=result.get("safety_notice"),
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="The assistant is temporarily unavailable. Please try again.") from exc

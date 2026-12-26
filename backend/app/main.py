from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app import models  # noqa: F401 - register SQLAlchemy models
from app.catalogue import get_service, list_services, seed_catalogue
from app.schemas import ChatRequest, ChatResponse
from app.agents.graph import agent_graph


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Bootstrap tables for the first deployment. Use versioned migrations before
    # introducing schema changes to an existing production database.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_catalogue(db)
    yield


app = FastAPI(
    title="Makkal Thunai API",
    description="Secure, human-in-the-loop government-services assistance",
    version="0.3.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "makkal-thunai-api", "version": "0.3.0"}


@app.get("/api/services")
def services(
    state: str | None = Query(default=None, max_length=100),
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    items = list_services(db, state=state, query=q)
    return {"total": len(items), "items": items}


@app.get("/api/services/{service_id}")
def service_detail(service_id: str, db: Session = Depends(get_db)):
    item = get_service(db, service_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Service not found")
    return item


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        result = agent_graph.invoke({
            "user_message": request.message,
            "requested_language": request.language,
            "conversation_history": [turn.model_dump() for turn in request.history],
        })
        return ChatResponse(
            reply=result.get("final_reply", "மன்னிக்கவும். மீண்டும் முயற்சிக்கவும்."),
            detected_language=result.get("detected_language", "unknown"),
            service_id=result.get("service_id"),
            next_step="Review the guidance and use the official government portal for authentication and submission.",
            sources=result.get("sources", []),
            safety_notice=result.get("safety_notice"),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="The assistant is temporarily unavailable. Please try again.",
        ) from exc

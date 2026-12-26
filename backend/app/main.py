from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.schemas import ChatRequest, ChatResponse
from app.agents.graph import agent_graph

app = FastAPI(
    title="Makkal Thunai API",
    description="Secure, human-in-the-loop government-services assistance",
    version="0.2.0",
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
    return {"status": "ok", "service": "makkal-thunai-api", "version": "0.2.0"}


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

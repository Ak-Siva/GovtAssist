# Makkal Thunai — Secure Agentic AI for Government Services

Makkal Thunai is a Tamil-first, English-supported, human-in-the-loop assistant that helps citizens understand and navigate Indian government services.

## Project principles
- Conversational assistance in simple Tamil and English.
- Agentic planning and tool orchestration using LangGraph.
- Guidance grounded in verified official government sources.
- Citizens retain control of OTPs, passwords, payments, authentication and final submissions.
- Minimize collection and retention of sensitive personal information.

## Starter implementation
The `backend/` directory contains a FastAPI + LangGraph MVP scaffold:
- Request understanding and service intent classification
- Knowledge retrieval placeholder (no unverified requirements are hardcoded)
- Citizen-friendly response generation
- Safety boundary notice
- Health endpoint and API schema

## Run locally
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Add your LLM API key to .env
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Environment
See `backend/.env.example`. Never commit real API keys or credentials.

## Current limitations
This is an early development scaffold, not a production government-service platform. The knowledge retrieval layer must be connected to verified official sources before giving current eligibility, fees, document lists or deadlines. No portal login, OTP handling, payment or final-submission automation is implemented.

## Roadmap
1. Verified official-source ingestion and freshness tracking.
2. Multilingual Tamil/English conversation tests.
3. Service-specific workflows (starting with PAN assistance).
4. Consent-based persistence and privacy controls.
5. Voice input/output.
6. Security testing, monitoring and deployment readiness.

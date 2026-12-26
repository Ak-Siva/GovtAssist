# Makkal Thunai — Secure Agentic AI for Government Services

Makkal Thunai is a Tamil-first, English-supported, human-in-the-loop assistant that helps citizens understand and navigate Indian government services.

## Project principles
- Conversational assistance in simple Tamil and English.
- Agentic planning and tool orchestration using LangGraph.
- Guidance grounded in verified official government sources.
- Citizens retain control of OTPs, passwords, payments, authentication and final submissions.
- Minimize collection and retention of sensitive personal information.

## Repository structure
- `frontend/` — React + Vite citizen-facing application.
- `backend/` — FastAPI + LangGraph AI engine.
- `docs/` — project documentation (planned).

## Frontend
The frontend includes:
- Responsive desktop and mobile layout.
- Tamil / English language selector.
- Chat interface with suggested service prompts.
- Browser speech recognition input where supported.
- Browser text-to-speech for assistant responses.
- Service directory, applications placeholder and document assistant.
- Backend API integration through `VITE_API_BASE_URL`.

Run:
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

## Backend
The backend MVP scaffold includes:
- Request understanding and service intent classification.
- Knowledge retrieval placeholder (no unverified requirements are hardcoded).
- Citizen-friendly response generation.
- Safety boundary notice.
- Health endpoint and API schema.

Run:
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Add your LLM API key to backend/.env
uvicorn app.main:app --reload
```

Open frontend at the Vite URL (normally `http://localhost:5173`) and backend docs at `http://127.0.0.1:8000/docs`.

## Environment
- Backend: `backend/.env.example`
- Frontend: `frontend/.env.example`

Never commit real API keys, passwords, OTPs or credentials.

## Current limitations
This is an early development scaffold, not a production government-service platform. The knowledge retrieval layer must be connected to verified official sources before giving current eligibility, fees, document lists or deadlines. No portal login, OTP handling, payment or final-submission automation is implemented. Application history is currently a UI placeholder and is not persisted.

## Roadmap
1. Verified official-source ingestion and freshness tracking.
2. Multilingual Tamil/English conversation tests.
3. Service-specific workflows (starting with PAN assistance).
4. Consent-based persistence and privacy controls.
5. Voice input/output improvements and accessibility testing.
6. Security testing, monitoring and deployment readiness.

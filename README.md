# Makkal Thunai — Citizen-friendly Government Services Assistant

Makkal Thunai is a Tamil-first, English-supported assistant that helps people explain a government-service need in everyday language, understand the right service, prepare a checklist and navigate the official process.

**It is an independent guidance platform, not a government authority.** Citizens retain control of OTPs, passwords, identity verification, payments, declarations and final submission.

## Live project

- Frontend: https://ak-siva.github.io/GovtAssist/
- Repository: https://github.com/Ak-Siva/GovtAssist
- Frontend hosting: GitHub Pages
- Backend: local development currently; deploy separately before public AI chat can work.

## Current implementation

- React 18 + Vite responsive citizen interface.
- Tamil / English language selector.
- Browser voice input and speech output where supported.
- LangGraph + FastAPI conversational AI API.
- Source-backed Tamil Nadu Smart Family Card member-add guidance.
- One-question clarification for newborn, marriage-related and other member additions.
- Official source links and safety reminders in assistant responses.
- Frontend build/deploy workflow and backend/frontend CI workflow.

The current knowledge catalogue is a first vertical, not a complete government-service database or production RAG platform.

## Architecture and delivery plan

See [docs/architecture.md](docs/architecture.md) for:
- System architecture and module boundaries.
- Core data model.
- Source governance and freshness requirements.
- API integration and privacy policy.
- Delivery phases and definition of done.

## Run locally on Windows

### 1. Backend

Open PowerShell:

```powershell
cd GovtAssist\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your own LLM provider key to `backend/.env`. Do not commit this file.

Start the API:

```powershell
uvicorn app.main:app --reload
```

- Health: http://127.0.0.1:8000/health
- API docs: http://127.0.0.1:8000/docs

### 2. Frontend

Open a second PowerShell window:

```powershell
cd GovtAssist\frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL shown in the terminal (normally http://localhost:5173).

For local development, `VITE_API_BASE_URL` should point to `http://127.0.0.1:8000`. For the deployed frontend, it must point to the deployed backend URL and the backend CORS allowlist must include `https://ak-siva.github.io`.

## Tests

From `backend/` with the virtual environment active:

```powershell
python -m pytest -q
```

The GitHub Actions CI workflow runs backend tests and a frontend production build for pull requests and relevant pushes.

## Environment variables

Backend `backend/.env`:

- `OPENAI_API_KEY` — LLM provider key.
- `OPENAI_MODEL` — model name supported by the configured provider.
- `APP_ENV` — environment name.
- `ALLOWED_ORIGINS` — comma-separated frontend origins.

Frontend `frontend/.env`:

- `VITE_API_BASE_URL` — public backend base URL.

Never place secrets in frontend variables: Vite exposes `VITE_*` values to browsers.

## Government API integrations

API Setu is a discovery and access platform. Individual APIs can require consumer registration, provider approval, credentials, scopes and consent. We will implement adapters only after the relevant provider has authorized the use case. Until then, the assistant links to official portals and uses verified public information; it does not pretend to submit applications or fetch private citizen records.

## Current limitations

- The backend is not deployed yet.
- Public visitors cannot use the live AI chat until a backend URL and secret are configured.
- Ration-card guidance is the first curated service; other listed categories are not yet backed by complete verified requirements.
- Conversation persistence, accounts, admin publishing, secure document handling and real API integrations are not implemented.
- No official application is submitted or modified by the assistant.

## Project status

This repository is under active development. A feature is considered complete only after implementation, automated tests, source review and deployment verification.

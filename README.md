# Makkal Thunai — Citizen-friendly Government Services Assistant

Makkal Thunai is a Tamil-first, English-supported assistant that helps people explain a government-service need in everyday language, understand the right service, prepare a checklist and navigate the official process.

**It is an independent guidance platform, not a government authority.** Citizens retain control of OTPs, passwords, identity verification, payments, declarations and final submission.

## Live project

- Frontend: https://ak-siva.github.io/GovtAssist/
- Repository: https://github.com/Ak-Siva/GovtAssist
- Frontend hosting: GitHub Pages
- Backend: FastAPI deployment configured separately

## Current implementation

- React 18 + Vite responsive citizen interface.
- Tamil / English language selector.
- Browser voice input and speech output where supported.
- LangGraph + FastAPI conversational API.
- Deterministic fallback intent recognition when local AI is disabled.
- Optional Ollama-powered semantic intent understanding for Tamil, Tanglish and English in local development.
- Structured intent extraction constrained to published service-catalogue IDs.
- Recent-turn conversation context and one-question clarification.
- Database-backed service catalogue with source verification and version history.
- Local-model responses grounded only in supplied verified service facts; no facts are invented when verification is pending.
- Ollama is local-development-only in this branch; the public Render backend remains on its non-LLM fallback.
- Citizen-controlled official-portal handoff and safety reminders.

The knowledge catalogue is a first vertical, not a complete government-service database. Seeded guidance remains review-required until an administrator verifies and publishes its sources.

## Architecture

See [docs/architecture.md](docs/architecture.md) and [docs/ai-providers.md](docs/ai-providers.md).

## Run locally on Windows

### 1. Backend

Open PowerShell:

```powershell
cd GovtAssist\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
```

The API works without an external LLM key. By default, it uses deterministic responses and verified service knowledge.

To enable optional local AI, install Ollama on your computer, then run:

```powershell
ollama pull qwen3:4b
```

Set these values in `backend/.env` (this enables both semantic understanding and local response generation):

```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b
```

Keep Ollama bound to localhost. Do not expose its port to the public internet or create a public tunnel. The local model is never used by the public Render deployment.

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

GitHub Actions runs backend tests, migration checks and a frontend production build.

## Environment variables

Backend `backend/.env`:

- `LLM_PROVIDER=none` (default) or `ollama` (local development only).
- `OLLAMA_BASE_URL`, `OLLAMA_MODEL` and `OLLAMA_TIMEOUT_SECONDS` for optional local Ollama.
- `APP_ENV`, `ALLOWED_ORIGINS` and `DATABASE_URL`.
- Admin credentials and token secret, configured only in the backend host.

Frontend `frontend/.env`:

- `VITE_API_BASE_URL` — public backend base URL.

Never place secrets in frontend variables: Vite exposes `VITE_*` values to browsers.

## Government API integrations

API Setu is a discovery and access platform. Individual APIs can require consumer registration, provider approval, credentials, scopes and consent. Discovery does not equal permission. We implement adapters only after the relevant provider has authorized the use case. Until then, the assistant links to official portals and uses verified public information; it does not pretend to submit applications or fetch private citizen records.

## Safety and privacy

- The public backend does not call a paid or remote LLM provider by default.
- The optional Ollama connector accepts loopback URLs only and is disabled in production.
- No OTP, password, PIN, payment credential or full identity number should be shared in chat.
- The citizen performs identity verification, payment, declarations and final submission on the official portal.
- Government facts are shown as verified only after an authenticated reviewer publishes current official sources.

## Project status

This repository is under active development. A feature is complete only after implementation, automated tests, source review and deployment verification.

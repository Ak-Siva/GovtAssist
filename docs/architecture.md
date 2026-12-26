# Makkal Thunai — Platform Architecture

## 1. Product goal

Makkal Thunai is a citizen-facing assistant that translates everyday Tamil and English requests into clear, source-backed guidance for Indian public services. It is an independent assistance layer, not a government authority and not a replacement for official portals or service centres.

## 2. Product boundaries

### The assistant may
- Understand a citizen's goal and ask one concise clarification question at a time.
- Identify a likely service and explain why it matches the request.
- Retrieve current guidance from approved official sources.
- Explain eligibility, documents, fees, deadlines and steps only when those details are supported by a current source.
- Prepare a citizen-reviewed checklist and explain portal navigation.
- Link to official application and status pages.
- Help the citizen understand a public error message after removing personal information.

### The assistant must not
- Ask for or store OTPs, passwords, PINs, payment credentials or full identity numbers.
- Bypass CAPTCHA, OTP, biometric checks, identity verification or other portal controls.
- submit a declaration, application or payment on the citizen's behalf.
- Claim that a request was submitted, accepted or approved without an authorized official integration confirming it.
- Guess a missing requirement or present an unofficial source as a government instruction.

## 3. Target architecture

```text
Citizen (web / mobile browser)
        |
        v
React + Vite frontend
  - Tamil / English
  - text and browser voice
  - chat and service directory
  - citizen-controlled official-portal handoff
        |
        | HTTPS, short-lived session token
        v
FastAPI application
  - request validation and rate limiting
  - session and consent boundaries
  - chat / service / feedback APIs
        |
        v
LangGraph orchestration
  1. language and intent understanding
  2. clarification / workflow state
  3. service catalogue lookup
  4. official-source retrieval
  5. grounded response composition
  6. safety and citation validation
        |
        +------> PostgreSQL
        |          - service catalogue metadata
        |          - source versions and freshness
        |          - optional, consented conversation metadata
        |
        +------> Document storage (later, private and short-lived)
        |
        +------> Government adapter interface
                   - official public information links
                   - approved API Setu / department APIs only
                   - sandbox adapters for development
        |
        v
Response with source links, next step and safety reminder
```

## 4. Main application modules

| Module | Responsibility | Planned implementation |
|---|---|---|
| Citizen experience | Accessible chat, voice, language and service discovery | React + Vite |
| API layer | Validation, rate limits, health, chat and service endpoints | FastAPI |
| AI orchestration | Multi-step intent, clarification and response workflow | LangGraph |
| Knowledge registry | Versioned service rules and official sources | PostgreSQL + JSON import |
| Retrieval | Search only approved, current source material | PostgreSQL full text initially; vector retrieval after evaluation |
| Workflow engine | Service-specific guided checklists and state | LangGraph + database |
| Integration adapters | Explicitly authorized external API calls | Provider-specific Python adapters |
| Admin console | Review source changes, publish service versions, inspect feedback | Role-protected web/API |
| Observability | Error traces, latency, source freshness and safe audit events | Structured logs and metrics |

## 5. Core data model

- `services`: stable service ID, title, department, jurisdiction, official portal and publication state.
- `service_versions`: version number, effective date, review date, status and reviewer.
- `sources`: source URL, publisher, source type, retrieved time, checksum and trust classification.
- `requirements`: requirement text, scenario, applicability, source version and confidence.
- `workflow_steps`: ordered citizen-facing steps, required clarification and official handoff URL.
- `sessions`: random session ID, expiry and consent flags. Do not use identity numbers as session identifiers.
- `messages`: optional short-retention conversation content only with explicit consent; redact sensitive values before persistence.
- `feedback`: rating, issue category and optional redacted explanation.
- `integration_registry`: provider, API name, permission status, scopes, environment and secret reference (never the secret itself).

## 6. Knowledge governance

Every factual requirement shown to a citizen must have:
1. A source published by the responsible government department or another explicitly approved authority.
2. A URL and retrieval timestamp.
3. A service and jurisdiction match.
4. An effective date or a clear note that the date is not stated.
5. A review date and publication state.
6. A traceable version so old guidance can be withdrawn.

A source becoming unreachable or stale must not silently remain marked as current. If evidence is missing or contradictory, the assistant must say that it cannot verify the requirement and point to the official department contact or portal.

## 7. API integration policy

Use API Setu and department developer portals to discover possible APIs. Discovery does not equal permission. Each adapter remains disabled until the API publisher's approval, credentials, scopes, consent conditions and production terms are confirmed. Use sandbox or mock adapters until then. Do not scrape authenticated portals or automate protected actions.

## 8. Security and privacy baseline

- HTTPS in deployment; secrets only in host environment variables or a secret manager.
- No credentials or API keys in Git, frontend bundles, logs or chat transcripts.
- Validate and size-limit requests and uploads; apply rate limits.
- Keep citizen identity data out of prompts wherever possible.
- Encrypt any permitted document storage, restrict access and delete files on a short, documented retention schedule.
- Use role-based access for administrators and log administrative changes.
- Separate development, test and production environments.
- Add dependency scanning, automated tests, backup/restore checks and incident procedures before production use.
- Do not describe a feature as secure or production-ready until it has been tested.

## 9. Delivery phases and completion criteria

### Phase 1 — Reliable foundation
- Frontend and backend build in CI.
- API contract tests and source catalogue validation.
- Documented local setup and deployment environment.
- No secrets committed.

### Phase 2 — First complete citizen workflow
- Tamil and English intent tests.
- Ration-card member-add flow with scenario clarification.
- Current source links, source freshness and fallback behaviour.
- Citizen-reviewed official portal handoff.
- End-to-end tests with a mocked LLM.

### Phase 3 — Knowledge platform
- Admin-reviewed service/source catalogue.
- Versioning, review dates and stale-source warnings.
- Additional Tamil Nadu services only after source verification.

### Phase 4 — Accounts and application workspace
- Optional account system, consent controls and short retention.
- Saved checklists and citizen-entered reference labels.
- No storage of OTPs, passwords or full identity numbers.

### Phase 5 — Approved integrations
- API Setu/provider approval and sandbox tests.
- Consent and scope enforcement.
- Read-only status or document integrations first.
- Any write operation requires a separate risk review and explicit citizen confirmation.

### Phase 6 — Production readiness
- Security review, accessibility testing and load testing.
- Monitoring, backup/restore and incident response.
- Pilot with users and support feedback before broad release.

## 10. Definition of done

A feature is complete only when it has:
- A documented user journey and acceptance criteria.
- Working frontend and backend implementation.
- Input validation and safe failure behaviour.
- Unit/API tests and an end-to-end test where practical.
- Source citations for government facts.
- Accessible Tamil and English labels where the feature is citizen-facing.
- Deployment verification and updated documentation.

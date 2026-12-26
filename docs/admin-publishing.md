# Verified knowledge publishing

## Public service guidance

- GET /api/services returns published catalogue entries only.
- GET /api/services/{service_id} returns eligibility, document requirements, steps, official references, current knowledge version, and review state.
- GET /api/services/{service_id}/versions returns the public version history.

Seed content is imported once and never overwrites a database entry. Seed content starts in review-required state until a signed-in reviewer publishes a new version with verified source metadata. Entries older than 90 days are flagged for review.

## Administrator setup

Configure these backend-only environment variables in the hosting provider:

- ADMIN_USERNAME: unique administrator login.
- ADMIN_PASSWORD: a strong, unique password.
- ADMIN_TOKEN_SECRET: random secret of at least 32 characters. Rotating it invalidates all active admin tokens.
- OPENAI_API_KEY: stored only on the backend.

Never place these values in Vite variables, frontend files, Git, chat messages, or logs. Admin access tokens expire after 30 minutes.

## Publishing workflow

1. Sign in at POST /api/admin/login with username and password.
2. Keep the returned bearer token private; do not paste it into the citizen chat.
3. Review the service title, state, summary, official portal, eligibility, document checklist, scenarios, and steps.
4. Open each official government source and manually verify that it is current and supports the claim.
5. Submit POST /api/admin/services/{service_id}/publish with the bearer token. Every source must use HTTPS on a government/NIC domain and include verification_status=verified, verified_by equal to the signed-in admin, and verified_at.
6. The API writes a new immutable service version, source verification records, and an audit event in one database transaction.
7. Confirm the public service detail endpoint shows the new version and source status.

Publishing updates an existing service record only. Adding a brand-new service requires a reviewed knowledge import/migration. This avoids exposing an unauthenticated create endpoint.

## Security boundaries

- Public catalogue endpoints are read-only.
- Publishing requires an authenticated admin bearer token.
- Only HTTPS government/NIC source domains are accepted.
- Source checks are human-reviewed; the API does not automatically fetch arbitrary URLs.
- OTPs, passwords, PINs, payments, identity verification, and final government submissions remain citizen-controlled.
- Use HTTPS in production and store secrets only in the hosting provider's secret manager.

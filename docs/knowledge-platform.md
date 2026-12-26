# Service knowledge platform

## Current implementation

The backend now stores published service catalogue entries in SQLAlchemy-backed storage.

- Local development defaults to SQLite (`sqlite:///./makkal_thunai.db`).
- Production can use PostgreSQL with `postgresql+psycopg://...`.
- On first startup, the API creates the initial tables and imports valid JSON knowledge files from `backend/app/knowledge/`.
- Seeding is insert-only: an existing database record is never silently overwritten by a JSON file.
- Only entries with status `published` are returned by public catalogue endpoints.

## Public endpoints

- `GET /api/services` — list published services.
- `GET /api/services?state=Tamil%20Nadu` — filter by state.
- `GET /api/services?q=ration` — search service name, summary, state or ID.
- `GET /api/services/{service_id}` — retrieve one service, including scenarios, process steps and source links.

## Environment

Set `DATABASE_URL` in the backend environment. For local development, the default SQLite URL is sufficient. For PostgreSQL, install dependencies from `backend/requirements.txt` and use the psycopg SQLAlchemy URL form.

Never commit production database credentials. Use the hosting provider's secret environment-variable settings.

## Important limitations

This is the first database-backed catalogue foundation, not yet a full content-management system. There is no admin publishing API, authentication/authorization, review workflow, source freshness scheduler, or Alembic migration history yet. The current startup table creation is suitable for the initial schema only; use reviewed, versioned migrations before changing an established production schema. Government portal links and source dates must be reviewed before relying on guidance for a real application.

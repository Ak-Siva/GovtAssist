"""Enable row-level security on all application tables in public schema.

The API connects using the trusted backend database role. No PostgREST/anon
policies are created: browser clients must use FastAPI, never direct table access.
"""
from alembic import op

revision = "20261226_0002"
down_revision = "20261226_0001"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    for table in (
        "admin_audit_logs",
        "alembic_version",
        "service_versions",
        "services",
        "source_records",
        "agent_tasks",
    ):
        op.execute(f'ALTER TABLE public."{table}" ENABLE ROW LEVEL SECURITY')


def downgrade():
    # Security posture should not be weakened automatically on rollback.
    pass

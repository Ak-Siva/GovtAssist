"""Enable row-level security on persisted agent task sessions.

Revision ID: 20261226_0004
Revises: 20261226_0003
"""
from alembic import op

revision = "20261226_0004"
down_revision = "20261226_0003"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute('ALTER TABLE public."agent_tasks" ENABLE ROW LEVEL SECURITY')


def downgrade():
    # Do not weaken database security automatically.
    pass

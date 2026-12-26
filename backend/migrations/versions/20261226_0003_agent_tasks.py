"""Persist citizen assistance task plans and progress.

Revision ID: 20261226_0003
Revises: 20261226_0002
"""
from alembic import op
import sqlalchemy as sa

revision = "20261226_0003"
down_revision = "20261226_0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "agent_tasks",
        sa.Column("session_id", sa.String(length=100), primary_key=True),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("service_id", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="in_progress"),
        sa.Column("current_step", sa.String(length=100), nullable=True),
        sa.Column("plan_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("context_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_agent_tasks_service_id", "agent_tasks", ["service_id"])


def downgrade():
    op.drop_index("ix_agent_tasks_service_id", table_name="agent_tasks")
    op.drop_table("agent_tasks")

"""Create versioned service knowledge and admin audit tables.

The first production migration also upgrades the earlier catalogue schema in place.
"""
from alembic import op
from sqlalchemy import inspect, text

from app.database import Base
from app import models  # noqa: F401

revision = "20261226_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    if "services" not in inspector.get_table_names():
        Base.metadata.create_all(bind=bind)
        return

    columns = {column["name"] for column in inspector.get_columns("services")}
    additions = {
        "eligibility_json": "TEXT NOT NULL DEFAULT '[]'",
        "requirements_json": "TEXT NOT NULL DEFAULT '[]'",
    }
    for name, definition in additions.items():
        if name not in columns:
            op.execute(text(f"ALTER TABLE services ADD COLUMN {name} {definition}"))
    Base.metadata.create_all(bind=bind)


def downgrade():
    # Knowledge history is retained intentionally; rollback is handled by restoring
    # a database snapshot rather than deleting published source/version history.
    pass

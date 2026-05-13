from __future__ import annotations

from alembic import op


revision = "0005_clinical_support_context"
down_revision = "0004_create_portal_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS clinical_priority TEXT")
    op.execute("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS clinical_summary TEXT")
    op.execute("ALTER TABLE portal.inferences ADD COLUMN IF NOT EXISTS clinical_priority TEXT")
    op.execute(
        "ALTER TABLE portal.inferences "
        "ADD COLUMN IF NOT EXISTS clinical_support JSONB NOT NULL DEFAULT '{}'::jsonb"
    )


def downgrade() -> None:
    op.drop_column("inferences", "clinical_support", schema="portal")
    op.drop_column("inferences", "clinical_priority", schema="portal")
    op.drop_column("patients", "clinical_summary", schema="portal")
    op.drop_column("patients", "clinical_priority", schema="portal")

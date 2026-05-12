from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_create_portal_tables"
down_revision = "0003_transform_storage_key"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS portal")

    op.create_table(
        "patients",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("sex", sa.Text(), nullable=True),
        sa.Column(
            "conditions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("risk_level", sa.Text(), nullable=False, server_default="media"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("model_suspicion", sa.Text(), nullable=True),
        sa.Column("model_confidence", sa.Float(), nullable=True),
        sa.Column("last_inference_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_prediction", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        schema="portal",
    )
    op.create_index(
        "ix_portal_patients_updated_at",
        "patients",
        ["updated_at"],
        schema="portal",
    )

    op.create_table(
        "inferences",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("patient_id", sa.Text(), nullable=True),
        sa.Column("image_ref", sa.Text(), nullable=False),
        sa.Column("prediction", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column(
            "probabilities",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("predicted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("model_ref", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["portal.patients.id"],
            name="fk_portal_inferences_patient",
            ondelete="SET NULL",
        ),
        schema="portal",
    )
    op.create_index(
        "ix_portal_inferences_predicted_at",
        "inferences",
        ["predicted_at"],
        schema="portal",
    )


def downgrade() -> None:
    op.drop_index("ix_portal_inferences_predicted_at", table_name="inferences", schema="portal")
    op.drop_table("inferences", schema="portal")
    op.drop_index("ix_portal_patients_updated_at", table_name="patients", schema="portal")
    op.drop_table("patients", schema="portal")
    op.execute("DROP SCHEMA IF EXISTS portal")

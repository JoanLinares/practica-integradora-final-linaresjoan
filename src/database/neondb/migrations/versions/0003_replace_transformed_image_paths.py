from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0003_transform_storage_key"
down_revision = "0002_replace_local_image_paths"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "fact_image_transform",
        sa.Column("transformed_storage_key", sa.Text(), nullable=True),
        schema="warehouse",
    )
    op.drop_column("fact_image_transform", "transformed_path", schema="warehouse")


def downgrade() -> None:
    op.add_column(
        "fact_image_transform",
        sa.Column("transformed_path", sa.Text(), nullable=True),
        schema="warehouse",
    )
    op.drop_column("fact_image_transform", "transformed_storage_key", schema="warehouse")

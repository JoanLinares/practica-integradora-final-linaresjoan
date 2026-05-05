from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_replace_local_image_paths"
down_revision = "0001_create_star_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "dim_image",
        sa.Column("storage_provider", sa.String(length=50), nullable=True),
        schema="warehouse",
    )
    op.add_column(
        "dim_image",
        sa.Column("storage_key", sa.Text(), nullable=True),
        schema="warehouse",
    )
    op.drop_column("dim_image", "source_path", schema="warehouse")


def downgrade() -> None:
    op.add_column(
        "dim_image",
        sa.Column("source_path", sa.Text(), nullable=True),
        schema="warehouse",
    )
    op.drop_column("dim_image", "storage_key", schema="warehouse")
    op.drop_column("dim_image", "storage_provider", schema="warehouse")

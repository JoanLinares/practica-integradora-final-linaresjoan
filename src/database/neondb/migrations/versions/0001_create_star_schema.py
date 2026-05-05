from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_create_star_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS warehouse")

    op.create_table(
        "dim_date",
        sa.Column("date_key", sa.Integer(), primary_key=True),
        sa.Column("calendar_date", sa.Date(), nullable=False, unique=True),
        sa.Column("year", sa.SmallInteger(), nullable=False),
        sa.Column("quarter", sa.SmallInteger(), nullable=False),
        sa.Column("month", sa.SmallInteger(), nullable=False),
        sa.Column("day", sa.SmallInteger(), nullable=False),
        sa.Column("week_of_year", sa.SmallInteger(), nullable=False),
        sa.Column("day_name", sa.String(length=12), nullable=False),
        sa.Column("month_name", sa.String(length=12), nullable=False),
        sa.Column("is_weekend", sa.Boolean(), nullable=False),
        schema="warehouse",
    )

    op.create_table(
        "dim_patient",
        sa.Column("patient_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("patient_external_id", sa.Text(), nullable=True),
        sa.Column("gender", sa.String(length=20), nullable=True),
        sa.Column("birth_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("patient_external_id", name="uq_dim_patient_external_id"),
        schema="warehouse",
    )

    op.create_table(
        "dim_study",
        sa.Column("study_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("study_id", sa.Text(), nullable=True),
        sa.Column("patient_key", sa.BigInteger(), nullable=True),
        sa.Column("modality", sa.String(length=50), nullable=True),
        sa.Column("body_part", sa.String(length=50), nullable=True),
        sa.Column("acquisition_date", sa.Date(), nullable=True),
        sa.Column("source_system", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["patient_key"],
            ["warehouse.dim_patient.patient_key"],
            name="fk_dim_study_patient",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint("study_id", name="uq_dim_study_id"),
        schema="warehouse",
    )

    op.create_table(
        "dim_label",
        sa.Column("label_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("raw_label", sa.String(length=50), nullable=False),
        sa.Column("clinical_label", sa.String(length=50), nullable=True),
        sa.Column("class_id", sa.Integer(), nullable=True),
        sa.UniqueConstraint("raw_label", "class_id", name="uq_dim_label_raw_class"),
        schema="warehouse",
    )

    op.create_table(
        "dim_split",
        sa.Column("split_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("split_name", sa.String(length=20), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.UniqueConstraint("split_name", name="uq_dim_split_name"),
        schema="warehouse",
    )

    op.create_table(
        "dim_quality_status",
        sa.Column("quality_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("quality_status", sa.String(length=30), nullable=False),
        sa.Column("issues_normalized", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.UniqueConstraint(
            "quality_status",
            "issues_normalized",
            name="uq_dim_quality_status",
        ),
        schema="warehouse",
    )

    op.create_table(
        "dim_model",
        sa.Column("model_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("model_version", sa.String(length=50), nullable=True),
        sa.Column("training_run_id", sa.String(length=100), nullable=True),
        sa.Column("framework", sa.String(length=50), nullable=True),
        sa.Column("input_shape", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("model_name", "model_version", name="uq_dim_model_name"),
        schema="warehouse",
    )

    op.create_table(
        "dim_image",
        sa.Column("image_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("image_id", sa.String(length=64), nullable=True),
        sa.Column("study_key", sa.BigInteger(), nullable=True),
        sa.Column("patient_key", sa.BigInteger(), nullable=True),
        sa.Column("source_path", sa.Text(), nullable=True),
        sa.Column("relative_path", sa.Text(), nullable=True),
        sa.Column("file_name", sa.Text(), nullable=True),
        sa.Column("extension", sa.String(length=10), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("modified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sha256", sa.String(length=64), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("image_mode", sa.String(length=20), nullable=True),
        sa.Column("image_format", sa.String(length=20), nullable=True),
        sa.Column("is_valid_image", sa.Boolean(), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["study_key"],
            ["warehouse.dim_study.study_key"],
            name="fk_dim_image_study",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["patient_key"],
            ["warehouse.dim_patient.patient_key"],
            name="fk_dim_image_patient",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint("image_id", name="uq_dim_image_id"),
        sa.UniqueConstraint("sha256", name="uq_dim_image_sha256"),
        schema="warehouse",
    )

    op.create_table(
        "fact_image_quality",
        sa.Column(
            "quality_fact_key",
            sa.BigInteger(),
            sa.Identity(always=False),
            primary_key=True,
        ),
        sa.Column("image_key", sa.BigInteger(), nullable=False),
        sa.Column("label_key", sa.BigInteger(), nullable=True),
        sa.Column("split_key", sa.BigInteger(), nullable=True),
        sa.Column("quality_key", sa.BigInteger(), nullable=True),
        sa.Column("ingested_date_key", sa.Integer(), nullable=True),
        sa.Column("is_duplicate", sa.Boolean(), nullable=True),
        sa.Column("is_incomplete", sa.Boolean(), nullable=True),
        sa.Column("quality_issues", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["image_key"],
            ["warehouse.dim_image.image_key"],
            name="fk_fact_image_quality_image",
        ),
        sa.ForeignKeyConstraint(
            ["label_key"],
            ["warehouse.dim_label.label_key"],
            name="fk_fact_image_quality_label",
        ),
        sa.ForeignKeyConstraint(
            ["split_key"],
            ["warehouse.dim_split.split_key"],
            name="fk_fact_image_quality_split",
        ),
        sa.ForeignKeyConstraint(
            ["quality_key"],
            ["warehouse.dim_quality_status.quality_key"],
            name="fk_fact_image_quality_quality",
        ),
        sa.ForeignKeyConstraint(
            ["ingested_date_key"],
            ["warehouse.dim_date.date_key"],
            name="fk_fact_image_quality_date",
        ),
        schema="warehouse",
    )

    op.create_table(
        "fact_image_transform",
        sa.Column(
            "transform_fact_key",
            sa.BigInteger(),
            sa.Identity(always=False),
            primary_key=True,
        ),
        sa.Column("image_key", sa.BigInteger(), nullable=False),
        sa.Column("target_width", sa.Integer(), nullable=True),
        sa.Column("target_height", sa.Integer(), nullable=True),
        sa.Column("pixel_scaling", sa.String(length=20), nullable=True),
        sa.Column("color_mode", sa.String(length=20), nullable=True),
        sa.Column("model_input_shape", sa.String(length=50), nullable=True),
        sa.Column("transformed_path", sa.Text(), nullable=True),
        sa.Column("transformed_date_key", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["image_key"],
            ["warehouse.dim_image.image_key"],
            name="fk_fact_image_transform_image",
        ),
        sa.ForeignKeyConstraint(
            ["transformed_date_key"],
            ["warehouse.dim_date.date_key"],
            name="fk_fact_image_transform_date",
        ),
        schema="warehouse",
    )

    op.create_table(
        "fact_radiography_inference",
        sa.Column(
            "inference_fact_key",
            sa.BigInteger(),
            sa.Identity(always=False),
            primary_key=True,
        ),
        sa.Column("image_key", sa.BigInteger(), nullable=False),
        sa.Column("patient_key", sa.BigInteger(), nullable=True),
        sa.Column("model_key", sa.BigInteger(), nullable=True),
        sa.Column("predicted_label_key", sa.BigInteger(), nullable=True),
        sa.Column("prediction_score", sa.Numeric(5, 4), nullable=True),
        sa.Column("predicted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("predicted_date_key", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["image_key"],
            ["warehouse.dim_image.image_key"],
            name="fk_fact_inference_image",
        ),
        sa.ForeignKeyConstraint(
            ["patient_key"],
            ["warehouse.dim_patient.patient_key"],
            name="fk_fact_inference_patient",
        ),
        sa.ForeignKeyConstraint(
            ["model_key"],
            ["warehouse.dim_model.model_key"],
            name="fk_fact_inference_model",
        ),
        sa.ForeignKeyConstraint(
            ["predicted_label_key"],
            ["warehouse.dim_label.label_key"],
            name="fk_fact_inference_label",
        ),
        sa.ForeignKeyConstraint(
            ["predicted_date_key"],
            ["warehouse.dim_date.date_key"],
            name="fk_fact_inference_date",
        ),
        schema="warehouse",
    )

    op.create_table(
        "fact_pipeline_run",
        sa.Column("run_fact_key", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("pipeline_run_id", sa.String(length=64), nullable=False),
        sa.Column("stage", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Numeric(10, 2), nullable=True),
        sa.Column("records_in", sa.Integer(), nullable=True),
        sa.Column("records_out", sa.Integer(), nullable=True),
        sa.Column("errors_count", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("pipeline_run_id", name="uq_fact_pipeline_run_id"),
        schema="warehouse",
    )

    op.create_index(
        "ix_dim_image_sha256",
        "dim_image",
        ["sha256"],
        unique=True,
        schema="warehouse",
    )
    op.create_index(
        "ix_fact_image_quality_image",
        "fact_image_quality",
        ["image_key"],
        schema="warehouse",
    )
    op.create_index(
        "ix_fact_inference_image",
        "fact_radiography_inference",
        ["image_key"],
        schema="warehouse",
    )
    op.create_index(
        "ix_fact_inference_model",
        "fact_radiography_inference",
        ["model_key"],
        schema="warehouse",
    )


def downgrade() -> None:
    op.drop_index("ix_fact_inference_model", table_name="fact_radiography_inference", schema="warehouse")
    op.drop_index("ix_fact_inference_image", table_name="fact_radiography_inference", schema="warehouse")
    op.drop_index("ix_fact_image_quality_image", table_name="fact_image_quality", schema="warehouse")
    op.drop_index("ix_dim_image_sha256", table_name="dim_image", schema="warehouse")

    op.drop_table("fact_pipeline_run", schema="warehouse")
    op.drop_table("fact_radiography_inference", schema="warehouse")
    op.drop_table("fact_image_transform", schema="warehouse")
    op.drop_table("fact_image_quality", schema="warehouse")
    op.drop_table("dim_image", schema="warehouse")
    op.drop_table("dim_model", schema="warehouse")
    op.drop_table("dim_quality_status", schema="warehouse")
    op.drop_table("dim_split", schema="warehouse")
    op.drop_table("dim_label", schema="warehouse")
    op.drop_table("dim_study", schema="warehouse")
    op.drop_table("dim_patient", schema="warehouse")
    op.drop_table("dim_date", schema="warehouse")

    op.execute("DROP SCHEMA IF EXISTS warehouse")

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from src.pipeline.config import PipelineSettings


LOCAL_ONLY_COLUMNS = {"source_path", "transformed_path"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_default(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def prepare_dataframe_for_neon(dataframe: pd.DataFrame) -> pd.DataFrame:
    shared_dataframe = dataframe.copy()
    local_columns = [column for column in LOCAL_ONLY_COLUMNS if column in shared_dataframe.columns]
    if local_columns:
        shared_dataframe = shared_dataframe.drop(columns=local_columns)
    return shared_dataframe


def _quote_identifier(identifier: str) -> str:
    return f'"{identifier.replace(chr(34), chr(34) * 2)}"'


def _qualified_table_name(table_name: str, schema: str | None = None) -> str:
    quoted_table = _quote_identifier(table_name)
    if not schema:
        return quoted_table
    return f"{_quote_identifier(schema)}.{quoted_table}"


def _normalize_sql_value(value: Any) -> str | None:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=True, default=_json_default)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, bool):
        return "true" if value else "false"
    if hasattr(value, "item"):
        value = value.item()
    if pd.isna(value):
        return None
    return str(value)


def _write_dataframe_table(
    connection,
    dataframe: pd.DataFrame,
    table_name: str,
    schema: str | None = None,
    if_exists: str = "replace",
    chunksize: int = 500,
) -> None:
    columns = [str(column) for column in dataframe.columns]
    if not columns:
        raise ValueError(f"Dataframe for table {table_name} does not contain columns")

    if schema:
        connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {_quote_identifier(schema)}"))

    qualified_table = _qualified_table_name(table_name, schema)
    column_definitions = ", ".join(f"{_quote_identifier(column)} TEXT" for column in columns)

    if if_exists == "replace":
        connection.execute(text(f"DROP TABLE IF EXISTS {qualified_table}"))
        connection.execute(text(f"CREATE TABLE {qualified_table} ({column_definitions})"))
    elif if_exists == "append":
        connection.execute(text(f"CREATE TABLE IF NOT EXISTS {qualified_table} ({column_definitions})"))
    elif if_exists == "fail":
        connection.execute(text(f"CREATE TABLE {qualified_table} ({column_definitions})"))
    else:
        raise ValueError(f"Unsupported if_exists value: {if_exists}")

    if dataframe.empty:
        return

    insert_columns = ", ".join(_quote_identifier(column) for column in columns)
    values_clause = ", ".join(f":value_{index}" for index in range(len(columns)))
    insert_statement = text(
        f"INSERT INTO {qualified_table} ({insert_columns}) VALUES ({values_clause})"
    )

    records: list[dict[str, str | None]] = []
    for row in dataframe.itertuples(index=False, name=None):
        records.append(
            {
                f"value_{index}": _normalize_sql_value(value)
                for index, value in enumerate(row)
            }
        )

        if len(records) >= chunksize:
            connection.execute(insert_statement, records)
            records = []

    if records:
        connection.execute(insert_statement, records)


def _mongo_database(settings: PipelineSettings):
    if not settings.mongo_uri:
        return None

    client = MongoClient(
        settings.mongo_uri,
        serverSelectionTimeoutMS=settings.mongo_timeout_ms,
    )
    client.admin.command("ping")
    return client[settings.mongo_db]


def log_event(
    settings: PipelineSettings,
    stage: str,
    level: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> None:
    document = {
        "timestamp": _utc_now(),
        "stage": stage,
        "level": level.upper(),
        "message": message,
        "details": details or {},
    }

    print(f"[{document['level']}][{stage}] {message}")

    try:
        database = _mongo_database(settings)
        if database is not None:
            database[settings.mongo_logs_collection].insert_one(document)
    except PyMongoError as exc:
        print(f"[WARN][mongo] Log not saved: {exc.__class__.__name__}")


def save_output_to_mongo(
    settings: PipelineSettings,
    name: str,
    payload: dict[str, Any],
) -> bool:
    document = {
        "timestamp": _utc_now(),
        "name": name,
        "payload": payload,
    }

    try:
        database = _mongo_database(settings)
        if database is None:
            return False
        database[settings.mongo_outputs_collection].insert_one(document)
        return True
    except PyMongoError as exc:
        print(f"[WARN][mongo] Output not saved: {exc.__class__.__name__}")
        return False


def write_dataframe_to_neon(
    settings: PipelineSettings,
    dataframe: pd.DataFrame,
    table_name: str,
    if_exists: str = "replace",
) -> bool:
    if not settings.neon_database_url:
        print(f"[INFO][neon] Skipped table {table_name}: NEON_DATABASE_URL not configured")
        return False

    try:
        engine = create_engine(settings.neon_database_url, pool_pre_ping=True)
        shared_dataframe = prepare_dataframe_for_neon(dataframe)
        with engine.begin() as connection:
            _write_dataframe_table(connection, shared_dataframe, table_name, if_exists=if_exists)
        return True
    except (SQLAlchemyError, ValueError) as exc:
        print(f"[WARN][neon] Table {table_name} not saved: {exc.__class__.__name__}")
        return False


def write_radiography_warehouse_to_neon(
    settings: PipelineSettings,
    dataframe: pd.DataFrame,
) -> bool:
    if not settings.neon_database_url:
        print("[INFO][neon] Skipped warehouse load: NEON_DATABASE_URL not configured")
        return False

    required_columns = {"image_id", "relative_path", "storage_key", "split", "raw_label"}
    missing_columns = required_columns.difference(dataframe.columns)
    if missing_columns:
        print(f"[WARN][neon] Warehouse load skipped: missing columns {sorted(missing_columns)}")
        return False

    try:
        engine = create_engine(settings.neon_database_url, pool_pre_ping=True)
        shared_dataframe = prepare_dataframe_for_neon(dataframe)
        with engine.begin() as connection:
            _write_dataframe_table(
                connection,
                shared_dataframe,
                "_stg_radiography_manifest",
                schema="warehouse",
                if_exists="replace",
            )
            connection.execute(text(_WAREHOUSE_LOAD_SQL))
            connection.execute(text('DROP TABLE IF EXISTS warehouse."_stg_radiography_manifest"'))
        return True
    except (SQLAlchemyError, ValueError) as exc:
        print(f"[WARN][neon] Warehouse load failed: {exc.__class__.__name__}")
        return False


def write_json_summary_to_neon(
    settings: PipelineSettings,
    summary: dict[str, Any],
    table_name: str = "radiography_dataset_summary",
) -> bool:
    row = pd.DataFrame(
        [
            {
                "generated_at": _utc_now(),
                "summary_json": json.dumps(summary, ensure_ascii=True, default=_json_default),
            }
        ]
    )
    return write_dataframe_to_neon(settings, row, table_name)


_WAREHOUSE_LOAD_SQL = """
INSERT INTO warehouse.dim_label (raw_label, clinical_label, class_id)
SELECT DISTINCT
    NULLIF(raw_label::text, '') AS raw_label,
    NULLIF(clinical_label::text, '') AS clinical_label,
    NULLIF(class_id::text, '')::integer AS class_id
FROM warehouse._stg_radiography_manifest
WHERE NULLIF(raw_label::text, '') IS NOT NULL
ON CONFLICT ON CONSTRAINT uq_dim_label_raw_class
DO UPDATE SET clinical_label = EXCLUDED.clinical_label;

INSERT INTO warehouse.dim_split (split_name)
SELECT DISTINCT NULLIF(split::text, '') AS split_name
FROM warehouse._stg_radiography_manifest
WHERE NULLIF(split::text, '') IS NOT NULL
ON CONFLICT ON CONSTRAINT uq_dim_split_name DO NOTHING;

INSERT INTO warehouse.dim_quality_status (quality_status, issues_normalized)
SELECT DISTINCT
    COALESCE(NULLIF(quality_status::text, ''), 'unknown') AS quality_status,
    COALESCE(NULLIF(quality_issues_normalized::text, ''), 'none') AS issues_normalized
FROM warehouse._stg_radiography_manifest
ON CONFLICT ON CONSTRAINT uq_dim_quality_status DO NOTHING;

INSERT INTO warehouse.dim_image (
    image_id,
    storage_provider,
    storage_key,
    relative_path,
    file_name,
    extension,
    file_size_bytes,
    modified_at,
    sha256,
    width,
    height,
    image_mode,
    image_format,
    is_valid_image,
    ingested_at
)
SELECT
    NULLIF(image_id::text, '') AS image_id,
    COALESCE(NULLIF(storage_provider::text, ''), 'dataset') AS storage_provider,
    NULLIF(storage_key::text, '') AS storage_key,
    NULLIF(relative_path::text, '') AS relative_path,
    NULLIF(file_name::text, '') AS file_name,
    NULLIF(extension::text, '') AS extension,
    NULLIF(file_size_bytes::text, '')::bigint AS file_size_bytes,
    NULLIF(modified_at::text, '')::timestamptz AS modified_at,
    NULLIF(sha256::text, '') AS sha256,
    NULLIF(width::text, '')::integer AS width,
    NULLIF(height::text, '')::integer AS height,
    NULLIF(image_mode::text, '') AS image_mode,
    NULLIF(image_format::text, '') AS image_format,
    NULLIF(is_valid_image::text, '')::boolean AS is_valid_image,
    NULLIF(ingested_at::text, '')::timestamptz AS ingested_at
FROM warehouse._stg_radiography_manifest
WHERE NULLIF(image_id::text, '') IS NOT NULL
ON CONFLICT ON CONSTRAINT uq_dim_image_id
DO UPDATE SET
    storage_provider = EXCLUDED.storage_provider,
    storage_key = EXCLUDED.storage_key,
    relative_path = EXCLUDED.relative_path,
    file_name = EXCLUDED.file_name,
    extension = EXCLUDED.extension,
    file_size_bytes = EXCLUDED.file_size_bytes,
    modified_at = EXCLUDED.modified_at,
    sha256 = EXCLUDED.sha256,
    width = EXCLUDED.width,
    height = EXCLUDED.height,
    image_mode = EXCLUDED.image_mode,
    image_format = EXCLUDED.image_format,
    is_valid_image = EXCLUDED.is_valid_image,
    ingested_at = EXCLUDED.ingested_at;

DELETE FROM warehouse.fact_image_transform;
DELETE FROM warehouse.fact_image_quality;

INSERT INTO warehouse.fact_image_quality (
    image_key,
    label_key,
    split_key,
    quality_key,
    is_duplicate,
    is_incomplete,
    quality_issues
)
SELECT
    image.image_key,
    label.label_key,
    split.split_key,
    quality.quality_key,
    COALESCE(NULLIF(staging.is_duplicate::text, '')::boolean, false) AS is_duplicate,
    COALESCE(NULLIF(staging.is_incomplete::text, '')::boolean, false) AS is_incomplete,
    NULLIF(staging.quality_issues_normalized::text, '') AS quality_issues
FROM warehouse._stg_radiography_manifest AS staging
JOIN warehouse.dim_image AS image
    ON image.image_id = NULLIF(staging.image_id::text, '')
LEFT JOIN warehouse.dim_label AS label
    ON label.raw_label = NULLIF(staging.raw_label::text, '')
    AND label.class_id IS NOT DISTINCT FROM NULLIF(staging.class_id::text, '')::integer
LEFT JOIN warehouse.dim_split AS split
    ON split.split_name = NULLIF(staging.split::text, '')
LEFT JOIN warehouse.dim_quality_status AS quality
    ON quality.quality_status = COALESCE(NULLIF(staging.quality_status::text, ''), 'unknown')
    AND quality.issues_normalized = COALESCE(
        NULLIF(staging.quality_issues_normalized::text, ''),
        'none'
    );

INSERT INTO warehouse.fact_image_transform (
    image_key,
    target_width,
    target_height,
    pixel_scaling,
    color_mode,
    model_input_shape,
    transformed_storage_key
)
SELECT
    image.image_key,
    NULLIF(staging.target_width::text, '')::integer AS target_width,
    NULLIF(staging.target_height::text, '')::integer AS target_height,
    NULLIF(staging.pixel_scaling::text, '') AS pixel_scaling,
    NULLIF(staging.color_mode::text, '') AS color_mode,
    NULLIF(staging.model_input_shape::text, '') AS model_input_shape,
    NULLIF(staging.transformed_storage_key::text, '') AS transformed_storage_key
FROM warehouse._stg_radiography_manifest AS staging
JOIN warehouse.dim_image AS image
    ON image.image_id = NULLIF(staging.image_id::text, '');
"""

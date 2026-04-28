from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from src.pipeline.config import PipelineSettings


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_default(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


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
        with engine.begin() as connection:
            dataframe.to_sql(
                table_name,
                con=connection,
                if_exists=if_exists,
                index=False,
                chunksize=500,
                method="multi",
            )
        return True
    except (SQLAlchemyError, ValueError) as exc:
        print(f"[WARN][neon] Table {table_name} not saved: {exc.__class__.__name__}")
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

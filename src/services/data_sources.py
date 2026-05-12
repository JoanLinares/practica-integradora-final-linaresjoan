from __future__ import annotations

import os

from pymongo import MongoClient
from pymongo.errors import PyMongoError
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError


def resolve_database_url() -> str | None:
    return os.getenv("NEON_DATABASE_URL") or os.getenv("DATABASE_URL")


def create_neon_engine() -> Engine | None:
    database_url = resolve_database_url()
    if not database_url:
        return None

    return create_engine(database_url, pool_pre_ping=True)


def check_neon_connection(engine: Engine | None) -> tuple[bool, str]:
    if engine is None:
        return False, "Neon URL not configured"

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError as exc:
        return False, f"connection_failed: {exc.__class__.__name__}"


def resolve_mongo_uri() -> str | None:
    return os.getenv("MONGO_URI") or os.getenv("MONGODB_URI")


def resolve_mongo_db_name() -> str:
    return os.getenv("MONGO_DB", "hospital_support")


def create_mongo_client() -> MongoClient | None:
    mongo_uri = resolve_mongo_uri()
    if not mongo_uri:
        return None

    timeout_ms = int(os.getenv("MONGO_TIMEOUT_MS", "5000"))
    return MongoClient(mongo_uri, serverSelectionTimeoutMS=timeout_ms)


def check_mongo_connection(mongo_client: MongoClient | None) -> tuple[bool, str]:
    if mongo_client is None:
        return False, "Mongo URI not configured"

    try:
        mongo_client.admin.command("ping")
        return True, "connected"
    except PyMongoError as exc:
        return False, f"connection_failed: {exc.__class__.__name__}"

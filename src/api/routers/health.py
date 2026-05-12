from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify

from src.services.data_sources import (
    check_mongo_connection,
    check_neon_connection,
    resolve_mongo_db_name,
)


health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def api_health():
    db_connected, db_detail = check_neon_connection(current_app.extensions.get("neon_engine"))
    mongo_connected, mongo_detail = check_mongo_connection(current_app.extensions.get("mongo_client"))
    return jsonify(
        {
            "status": "ok",
            "service": "hospital-support",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": {
                "neondb": {
                    "connected": db_connected,
                    "detail": db_detail,
                },
                "mongodb": {
                    "connected": mongo_connected,
                    "detail": mongo_detail,
                    "database": resolve_mongo_db_name(),
                },
            },
        }
    )


@health_bp.get("/api/health/db")
def api_db_health():
    db_connected, db_detail = check_neon_connection(current_app.extensions.get("neon_engine"))
    return (
        jsonify(
            {
                "provider": "neondb",
                "connected": db_connected,
                "detail": db_detail,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ),
        200 if db_connected else 503,
    )


@health_bp.get("/api/health/mongo")
def api_mongo_health():
    mongo_connected, mongo_detail = check_mongo_connection(current_app.extensions.get("mongo_client"))
    return (
        jsonify(
            {
                "provider": "mongodb",
                "connected": mongo_connected,
                "detail": mongo_detail,
                "database": resolve_mongo_db_name(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ),
        200 if mongo_connected else 503,
    )

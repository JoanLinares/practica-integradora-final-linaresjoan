from __future__ import annotations

from typing import Any

from flask import current_app, jsonify
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.services.portal_repository import ensure_portal_schema


def resolve_portal_engine() -> tuple[Engine | None, tuple[Any, int] | None]:
    engine = current_app.extensions.get("neon_engine")
    if engine is None:
        return (
            None,
            (
                jsonify(
                    {
                        "status": "error",
                        "message": "NeonDB is required for portal patients. Configure NEON_DATABASE_URL or DATABASE_URL.",
                    }
                ),
                503,
            ),
        )

    if not current_app.extensions.get("portal_schema_ready"):
        try:
            ensure_portal_schema(engine)
        except SQLAlchemyError as exc:
            return (
                None,
                (
                    jsonify(
                        {
                            "status": "error",
                            "message": "NeonDB portal schema is not available",
                            "detail": exc.__class__.__name__,
                        }
                    ),
                    503,
                ),
            )
        current_app.extensions["portal_schema_ready"] = True

    return engine, None

from __future__ import annotations

import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError


load_dotenv()


def _resolve_database_url() -> str | None:
    return os.getenv("NEON_DATABASE_URL") or os.getenv("DATABASE_URL")


def _create_neon_engine() -> Engine | None:
    database_url = _resolve_database_url()
    if not database_url:
        return None

    return create_engine(database_url, pool_pre_ping=True)


def _check_neon_connection(engine: Engine | None) -> tuple[bool, str]:
    if engine is None:
        return False, "Neon URL not configured"

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError as exc:
        return False, f"connection_failed: {exc.__class__.__name__}"


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="src/web/templates",
        static_folder="src/web/static",
    )
    db_engine = _create_neon_engine()
    app.extensions["neon_engine"] = db_engine

    @app.get("/")
    def home():
        try:
            return render_template("index.html", project_name="Hospital Intelligent Support")
        except Exception:
            return (
                "<h1>Hospital Intelligent Support</h1>"
                "<p>Flask server is running.</p>"
                "<ul>"
                "<li>GET /api/health</li>"
                "<li>GET /api/health/db</li>"
                "<li>GET /api/v1/info</li>"
                "<li>POST /api/v1/predict/radiography</li>"
                "</ul>"
            )

    @app.get("/web/health")
    def web_health():
        return jsonify({"status": "ok", "layer": "web"})

    @app.get("/api/health")
    def api_health():
        db_connected, db_detail = _check_neon_connection(db_engine)
        return jsonify(
            {
                "status": "ok",
                "service": "hospital-support",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "database": {
                    "provider": "neondb",
                    "connected": db_connected,
                    "detail": db_detail,
                },
            }
        )

    @app.get("/api/health/db")
    def api_db_health():
        db_connected, db_detail = _check_neon_connection(db_engine)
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

    @app.get("/api/v1/info")
    def api_info():
        return jsonify(
            {
                "name": "Hospital Intelligent Support API",
                "version": "v1",
                "routes": {
                    "home": "/",
                    "api_health": "/api/health",
                    "api_db_health": "/api/health/db",
                    "api_info": "/api/v1/info",
                    "radiography_inference": "/api/v1/predict/radiography",
                },
            }
        )

    @app.post("/api/v1/predict/radiography")
    def predict_radiography():
        payload = request.get_json(silent=True) or {}
        image_ref = payload.get("image_ref")
        model_name = payload.get("model", "baseline")

        return (
            jsonify(
                {
                    "status": "queued",
                    "message": "Inference endpoint scaffolded. Connect your trained model here.",
                    "input_received": {
                        "image_ref": image_ref,
                        "model": model_name,
                    },
                }
            ),
            202,
        )

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    db_connected, db_detail = _check_neon_connection(app.extensions.get("neon_engine"))
    if db_connected:
        print("[startup] NeonDB connection: OK")
    else:
        print(f"[startup] NeonDB connection: ERROR ({db_detail})")

    app.run(host=host, port=port, debug=debug)

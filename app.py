from __future__ import annotations

import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from ml.models.radiography_classifier import (
    DEFAULT_MODEL_PATH,
    resolve_project_path,
)
from src.services.radiography_inference_service import predict_radiography_from_file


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


def _resolve_mongo_uri() -> str | None:
    return os.getenv("MONGO_URI") or os.getenv("MONGODB_URI")


def _resolve_mongo_db_name() -> str:
    return os.getenv("MONGO_DB", "hospital_support")


def _create_mongo_client() -> MongoClient | None:
    mongo_uri = _resolve_mongo_uri()
    if not mongo_uri:
        return None

    timeout_ms = int(os.getenv("MONGO_TIMEOUT_MS", "5000"))
    return MongoClient(mongo_uri, serverSelectionTimeoutMS=timeout_ms)


def _check_mongo_connection(mongo_client: MongoClient | None) -> tuple[bool, str]:
    if mongo_client is None:
        return False, "Mongo URI not configured"

    try:
        mongo_client.admin.command("ping")
        return True, "connected"
    except PyMongoError as exc:
        return False, f"connection_failed: {exc.__class__.__name__}"


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="src/web/templates",
        static_folder="src/web/static",
    )
    db_engine = _create_neon_engine()
    mongo_client = _create_mongo_client()
    mongo_db = mongo_client[_resolve_mongo_db_name()] if mongo_client is not None else None
    app.extensions["neon_engine"] = db_engine
    app.extensions["mongo_client"] = mongo_client
    app.extensions["mongo_db"] = mongo_db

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
                "<li>GET /api/health/mongo</li>"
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
        mongo_connected, mongo_detail = _check_mongo_connection(mongo_client)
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
                        "database": _resolve_mongo_db_name(),
                    },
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

    @app.get("/api/health/mongo")
    def api_mongo_health():
        mongo_connected, mongo_detail = _check_mongo_connection(mongo_client)
        return (
            jsonify(
                {
                    "provider": "mongodb",
                    "connected": mongo_connected,
                    "detail": mongo_detail,
                    "database": _resolve_mongo_db_name(),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            ),
            200 if mongo_connected else 503,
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
                    "api_mongo_health": "/api/health/mongo",
                    "api_info": "/api/v1/info",
                    "radiography_inference": "/api/v1/predict/radiography",
                },
            }
        )

    @app.post("/api/v1/predict/radiography")
    def predict_radiography():
        payload = request.get_json(silent=True) or {}
        image_ref = payload.get("image_ref")
        model_path = payload.get("model_path", str(DEFAULT_MODEL_PATH))

        if not image_ref:
            return jsonify({"status": "error", "message": "image_ref is required"}), 400

        image_path = resolve_project_path(image_ref)
        if not image_path.exists():
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "Image file not found",
                        "image_ref": str(image_path),
                    }
                ),
                400,
            )

        try:
            prediction = predict_radiography_from_file(image_path, model_path=model_path)
        except FileNotFoundError:
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": "Trained model artifact not found. Run python -m ml.models.train_radiography_model first.",
                        "model_path": str(resolve_project_path(model_path)),
                    }
                ),
                503,
            )

        return jsonify({"status": "completed", "input": {"image_ref": str(image_path)}, **prediction})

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

    mongo_connected, mongo_detail = _check_mongo_connection(app.extensions.get("mongo_client"))
    if mongo_connected:
        print(f"[startup] MongoDB connection: OK (db={_resolve_mongo_db_name()})")
    else:
        print(f"[startup] MongoDB connection: ERROR ({mongo_detail})")

    app.run(host=host, port=port, debug=debug)

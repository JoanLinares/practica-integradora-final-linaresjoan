from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask

from src.api.routers.health import health_bp
from src.api.routers.info import info_bp
from src.api.routers.inference import inference_bp
from src.api.routers.patients import patients_bp
from src.services.data_sources import (
    check_mongo_connection,
    check_neon_connection,
    create_mongo_client,
    create_neon_engine,
    resolve_mongo_db_name,
)
from src.services.portal_storage import UPLOAD_DIR, ensure_dir
from src.web.routers.portal import web_bp


load_dotenv()


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="src/web/templates",
        static_folder="src/web/static",
    )
    max_upload_mb = int(os.getenv("WEB_MAX_UPLOAD_MB", "10"))
    app.config["MAX_CONTENT_LENGTH"] = max_upload_mb * 1024 * 1024
    app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)
    ensure_dir(UPLOAD_DIR)

    db_engine = create_neon_engine()
    mongo_client = create_mongo_client()
    mongo_db = mongo_client[resolve_mongo_db_name()] if mongo_client is not None else None
    app.extensions["neon_engine"] = db_engine
    app.extensions["mongo_client"] = mongo_client
    app.extensions["mongo_db"] = mongo_db

    app.register_blueprint(web_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(info_bp)
    app.register_blueprint(patients_bp)
    app.register_blueprint(inference_bp)

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    db_connected, db_detail = check_neon_connection(app.extensions.get("neon_engine"))
    if db_connected:
        print("[startup] NeonDB connection: OK")
    else:
        print(f"[startup] NeonDB connection: ERROR ({db_detail})")

    mongo_connected, mongo_detail = check_mongo_connection(app.extensions.get("mongo_client"))
    if mongo_connected:
        print(f"[startup] MongoDB connection: OK (db={resolve_mongo_db_name()})")
    else:
        print(f"[startup] MongoDB connection: ERROR ({mongo_detail})")

    app.run(host=host, port=port, debug=debug)

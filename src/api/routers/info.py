from __future__ import annotations

from flask import Blueprint, jsonify


info_bp = Blueprint("info", __name__)


@info_bp.get("/api/v1/info")
def api_info():
    return jsonify(
        {
            "name": "Hospital Intelligent Support API",
            "version": "v1",
            "routes": {
                "home": "/",
                "web_portal": "/web",
                "api_health": "/api/health",
                "api_db_health": "/api/health/db",
                "api_mongo_health": "/api/health/mongo",
                "api_info": "/api/v1/info",
                "radiography_inference": "/api/v1/predict/radiography",
                "radiography_upload": "/api/v1/predict/radiography/upload",
                "patients": "/api/v1/patients",
                "inference_history": "/api/v1/inference",
            },
        }
    )

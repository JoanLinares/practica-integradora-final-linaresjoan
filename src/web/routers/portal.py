from __future__ import annotations

from flask import Blueprint, jsonify, render_template


web_bp = Blueprint("web", __name__)


@web_bp.get("/")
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
            "<li>POST /api/v1/predict/radiography/upload</li>"
            "<li>GET /api/v1/patients</li>"
            "<li>GET /api/v1/inference</li>"
            "</ul>"
        )


@web_bp.get("/web")
def web_portal():
    return render_template("index.html", project_name="Hospital Intelligent Support")


@web_bp.get("/web/health")
def web_health():
    return jsonify({"status": "ok", "layer": "web"})
from __future__ import annotations

from flask import Blueprint, jsonify, render_template


web_bp = Blueprint("web", __name__)


@web_bp.get("/")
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
            "<li>POST /api/v1/predict/radiography/upload</li>"
            "<li>GET /api/v1/patients</li>"
            "<li>GET /api/v1/inference</li>"
            "</ul>"
        )


@web_bp.get("/web")
def web_portal():
    return render_template("index.html", project_name="Hospital Intelligent Support")


@web_bp.get("/web/health")
def web_health():
    return jsonify({"status": "ok", "layer": "web"})

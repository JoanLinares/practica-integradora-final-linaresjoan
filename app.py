from __future__ import annotations

import os
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template, request


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="src/web/templates",
        static_folder="src/web/static",
    )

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
                "<li>GET /api/v1/info</li>"
                "<li>POST /api/v1/predict/radiography</li>"
                "</ul>"
            )

    @app.get("/web/health")
    def web_health():
        return jsonify({"status": "ok", "layer": "web"})

    @app.get("/api/health")
    def api_health():
        return jsonify(
            {
                "status": "ok",
                "service": "hospital-support",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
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
    app.run(host=host, port=port, debug=debug)

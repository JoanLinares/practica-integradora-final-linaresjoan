from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from ml.models.radiography_classifier import DEFAULT_MODEL_PATH, resolve_project_path
from src.services.portal_storage import (
    UPLOAD_DIR,
    create_inference_record,
    ensure_dir,
    is_allowed_image,
    load_inferences,
    load_patients,
    save_inferences,
    save_patients,
)
from src.services.radiography_inference_service import predict_radiography_from_file


inference_bp = Blueprint("inference", __name__)


@inference_bp.get("/api/v1/inference")
def api_inference_history():
    limit = request.args.get("limit")
    records = load_inferences()
    if limit:
        try:
            limit_value = max(int(limit), 1)
            records = records[:limit_value]
        except ValueError:
            pass
    return jsonify({"inferences": records})


@inference_bp.post("/api/v1/predict/radiography")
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


@inference_bp.post("/api/v1/predict/radiography/upload")
def predict_radiography_upload():
    if "image" not in request.files:
        return jsonify({"status": "error", "message": "image file is required"}), 400

    image_file = request.files["image"]
    if not image_file.filename:
        return jsonify({"status": "error", "message": "image filename is required"}), 400

    if not is_allowed_image(image_file.filename):
        return jsonify({"status": "error", "message": "unsupported image format"}), 400

    safe_name = secure_filename(image_file.filename)
    if not safe_name:
        return jsonify({"status": "error", "message": "invalid image filename"}), 400
    unique_name = f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}-{safe_name}"
    destination = UPLOAD_DIR / unique_name
    ensure_dir(UPLOAD_DIR)
    image_file.save(destination)

    relative_ref = (Path("ml") / "data" / "uploads" / unique_name).as_posix()
    model_path = request.form.get("model_path", str(DEFAULT_MODEL_PATH))
    patient_id = request.form.get("patient_id") or None
    notes = request.form.get("notes", "").strip()

    try:
        prediction = predict_radiography_from_file(destination, model_path=model_path)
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

    inference_summary = {
        "prediction": prediction.get("prediction"),
        "confidence": prediction.get("confidence"),
        "probabilities": prediction.get("probabilities", {}),
    }
    record = create_inference_record(relative_ref, patient_id, inference_summary, notes)

    inferences = load_inferences()
    inferences.insert(0, record)
    save_inferences(inferences[:500])

    if patient_id:
        patients = load_patients()
        for patient in patients:
            if patient.get("id") == patient_id:
                patient["last_inference_at"] = record["predicted_at"]
                patient["last_prediction"] = record["prediction"]
                patient["updated_at"] = datetime.now(timezone.utc).isoformat()
                break
        save_patients(patients)

    return jsonify(
        {
            "status": "completed",
            "input": {
                "image_ref": relative_ref,
                "patient_id": patient_id,
                "filename": safe_name,
            },
            "inference": inference_summary,
            "record": record,
        }
    )

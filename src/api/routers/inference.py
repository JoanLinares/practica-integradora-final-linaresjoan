from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.utils import secure_filename

from ml.models.radiography_classifier import (
    project_relative_ref,
    resolve_project_path,
)
from src.api.routers.portal_db import resolve_portal_engine
from src.services.clinical_context import build_clinical_support
from src.services.portal_repository import get_patient, list_inferences, save_inference_record
from src.services.portal_storage import (
    UPLOAD_DIR,
    create_inference_record,
    ensure_dir,
    is_allowed_image,
)
from src.services.radiography_inference_service import predict_radiography_from_file


inference_bp = Blueprint("inference", __name__)


@inference_bp.get("/api/v1/inference")
def api_inference_history():
    limit = request.args.get("limit")
    engine, error_response = resolve_portal_engine()
    if error_response:
        return error_response

    limit_value = None
    if limit:
        try:
            limit_value = max(int(limit), 1)
        except ValueError:
            pass
    try:
        records = list_inferences(engine, limit=limit_value)
        return jsonify({"inferences": records})
    except SQLAlchemyError as exc:
        return _database_error(exc)


@inference_bp.post("/api/v1/predict/radiography")
def predict_radiography():
    payload = request.get_json(silent=True) or {}
    image_ref = payload.get("image_ref")
    model_path = payload.get("model_path")

    if not image_ref:
        return jsonify({"status": "error", "message": "image_ref is required"}), 400

    image_path = resolve_project_path(image_ref)
    if not image_path.exists():
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Image file not found",
                    "image_ref": project_relative_ref(image_path),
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
                    "message": (
                        "Trained model artifact not found. "
                        "Run python -m src.pipeline.run_pipeline --train-models first."
                    ),
                    "model_path": project_relative_ref(model_path) if model_path else "auto",
                }
            ),
            503,
        )

    clinical_support = build_clinical_support(
        prediction,
        form_payload=payload.get("clinical_context") or {},
    )

    return jsonify(
        {
            "status": "completed",
            "input": {"image_ref": project_relative_ref(image_path)},
            **prediction,
            "clinical_support": clinical_support,
        }
    )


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

    model_path = request.form.get("model_path") or None
    patient_id = request.form.get("patient_id") or None
    notes = request.form.get("notes", "").strip()
    patient = None

    engine, error_response = resolve_portal_engine()
    if error_response:
        return error_response

    try:
        if patient_id:
            patient = get_patient(engine, patient_id)
        if patient_id and patient is None:
            return jsonify({"status": "error", "message": "patient not found"}), 404
    except SQLAlchemyError as exc:
        return _database_error(exc)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    unique_name = f"{timestamp}-{uuid.uuid4().hex[:8]}-{safe_name}"
    destination = UPLOAD_DIR / unique_name
    ensure_dir(UPLOAD_DIR)
    image_file.save(destination)
    relative_ref = (Path("ml") / "data" / "uploads" / unique_name).as_posix()

    try:
        prediction = predict_radiography_from_file(destination, model_path=model_path)
    except FileNotFoundError:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": (
                        "Trained model artifact not found. "
                        "Run python -m src.pipeline.run_pipeline --train-models first."
                    ),
                    "model_path": project_relative_ref(model_path) if model_path else "auto",
                }
            ),
            503,
        )

    inference_summary = {
        "prediction": prediction.get("prediction"),
        "display_prediction": prediction.get("display_prediction"),
        "confidence": prediction.get("confidence"),
        "candidate_prediction": prediction.get("candidate_prediction"),
        "candidate_display_prediction": prediction.get("candidate_display_prediction"),
        "candidate_confidence": prediction.get("candidate_confidence"),
        "probabilities": prediction.get("probabilities", {}),
        "decision": prediction.get("decision", {}),
        "model_path": prediction.get("model_path"),
    }
    clinical_support = build_clinical_support(
        prediction,
        patient=patient,
        form_payload=_form_clinical_context(),
    )
    inference_summary["clinical_support"] = clinical_support
    record = create_inference_record(
        relative_ref,
        patient_id,
        inference_summary,
        notes,
        clinical_support=clinical_support,
    )
    try:
        save_inference_record(engine, record)
        updated_patient = get_patient(engine, patient_id) if patient_id else None
    except SQLAlchemyError as exc:
        return _database_error(exc)

    return jsonify(
        {
            "status": "completed",
            "input": {
                "image_ref": relative_ref,
                "patient_id": patient_id,
                "filename": safe_name,
            },
            "inference": inference_summary,
            "clinical_support": clinical_support,
            "record": record,
            "patient": updated_patient,
        }
    )


def _database_error(exc: SQLAlchemyError):
    return (
        jsonify(
            {
                "status": "error",
                "message": "NeonDB operation failed",
                "detail": exc.__class__.__name__,
            }
        ),
        503,
    )


def _form_clinical_context() -> dict[str, str]:
    return {
        "age": request.form.get("age", ""),
        "sex": request.form.get("sex", ""),
        "conditions": request.form.get("conditions", ""),
        "risk_level": request.form.get("risk_level", ""),
        "notes": request.form.get("notes", ""),
    }

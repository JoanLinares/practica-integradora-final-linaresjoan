from __future__ import annotations

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import SQLAlchemyError

from src.api.routers.portal_db import resolve_portal_engine
from src.services.portal_repository import create_patient, delete_patient, list_patients, update_patient


patients_bp = Blueprint("patients", __name__)


@patients_bp.get("/api/v1/patients")
def api_patients_list():
    engine, error_response = resolve_portal_engine()
    if error_response:
        return error_response
    try:
        return jsonify({"patients": list_patients(engine)})
    except SQLAlchemyError as exc:
        return _database_error(exc)


@patients_bp.post("/api/v1/patients")
def api_patients_create():
    payload = request.get_json(silent=True) or {}
    full_name = str(payload.get("full_name", "")).strip()
    if not full_name:
        return jsonify({"status": "error", "message": "full_name is required"}), 400

    engine, error_response = resolve_portal_engine()
    if error_response:
        return error_response

    try:
        patient = create_patient(engine, payload)
        return jsonify({"status": "created", "patient": patient}), 201
    except SQLAlchemyError as exc:
        return _database_error(exc)


@patients_bp.put("/api/v1/patients/<patient_id>")
def api_patients_update(patient_id: str):
    payload = request.get_json(silent=True) or {}
    engine, error_response = resolve_portal_engine()
    if error_response:
        return error_response

    try:
        updated = update_patient(engine, patient_id, payload)
    except SQLAlchemyError as exc:
        return _database_error(exc)
    if updated:
        return jsonify({"status": "updated", "patient": updated})
    return jsonify({"status": "error", "message": "patient not found"}), 404


@patients_bp.delete("/api/v1/patients/<patient_id>")
def api_patients_delete(patient_id: str):
    engine, error_response = resolve_portal_engine()
    if error_response:
        return error_response

    try:
        deleted = delete_patient(engine, patient_id)
    except SQLAlchemyError as exc:
        return _database_error(exc)
    if not deleted:
        return jsonify({"status": "error", "message": "patient not found"}), 404
    return jsonify({"status": "deleted", "patient_id": patient_id})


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

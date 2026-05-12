from __future__ import annotations

from flask import Blueprint, jsonify, request

from src.services.portal_storage import create_patient, load_patients, save_patients, update_patient


patients_bp = Blueprint("patients", __name__)


@patients_bp.get("/api/v1/patients")
def api_patients_list():
    return jsonify({"patients": load_patients()})


@patients_bp.post("/api/v1/patients")
def api_patients_create():
    payload = request.get_json(silent=True) or {}
    full_name = str(payload.get("full_name", "")).strip()
    if not full_name:
        return jsonify({"status": "error", "message": "full_name is required"}), 400

    patient = create_patient(payload)
    patients = load_patients()
    patients.append(patient)
    save_patients(patients)
    return jsonify({"status": "created", "patient": patient}), 201


@patients_bp.put("/api/v1/patients/<patient_id>")
def api_patients_update(patient_id: str):
    payload = request.get_json(silent=True) or {}
    patients = load_patients()
    for patient in patients:
        if patient.get("id") == patient_id:
            updated = update_patient(patient, payload)
            save_patients(patients)
            return jsonify({"status": "updated", "patient": updated})
    return jsonify({"status": "error", "message": "patient not found"}), 404


@patients_bp.delete("/api/v1/patients/<patient_id>")
def api_patients_delete(patient_id: str):
    patients = load_patients()
    filtered = [patient for patient in patients if patient.get("id") != patient_id]
    if len(filtered) == len(patients):
        return jsonify({"status": "error", "message": "patient not found"}), 404
    save_patients(filtered)
    return jsonify({"status": "deleted", "patient_id": patient_id})

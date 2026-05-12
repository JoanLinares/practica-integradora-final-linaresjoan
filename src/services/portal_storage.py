from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEB_DATA_DIR = PROJECT_ROOT / "ml" / "data" / "processed" / "web"
PATIENTS_FILE = WEB_DATA_DIR / "patients.json"
INFERENCE_FILE = WEB_DATA_DIR / "inference.json"
UPLOAD_DIR = PROJECT_ROOT / "ml" / "data" / "uploads"
MODEL_REF = Path("ml") / "model_artifacts" / "radiography_classifier" / "radiography_classifier.pkl"
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def _default_patients() -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc).isoformat()
    return [
        {
            "id": "PAT-1001",
            "full_name": "Maria Ortega",
            "age": 61,
            "sex": "F",
            "diagnosis": "Neumonia sospechada",
            "conditions": ["hipertension"],
            "risk_level": "alta",
            "notes": "Seguimiento en unidad respiratoria",
            "created_at": now,
            "updated_at": now,
            "last_inference_at": None,
            "last_prediction": None,
        },
        {
            "id": "PAT-1002",
            "full_name": "Luis Navarro",
            "age": 44,
            "sex": "M",
            "diagnosis": "Control preventivo",
            "conditions": ["asma"],
            "risk_level": "media",
            "notes": "Programar nueva radiografia en 30 dias",
            "created_at": now,
            "updated_at": now,
            "last_inference_at": None,
            "last_prediction": None,
        },
        {
            "id": "PAT-1003",
            "full_name": "Elena Sanz",
            "age": 29,
            "sex": "F",
            "diagnosis": "COVID19 en seguimiento",
            "conditions": ["inmunodepresion"],
            "risk_level": "alta",
            "notes": "Aislamiento y control de saturacion",
            "created_at": now,
            "updated_at": now,
            "last_inference_at": None,
            "last_prediction": None,
        },
    ]


def load_patients() -> list[dict[str, Any]]:
    payload = _load_json(PATIENTS_FILE, {"patients": []})
    patients = list(payload.get("patients", []))
    if not patients:
        patients = _default_patients()
        _write_json(PATIENTS_FILE, {"patients": patients})
    return patients


def save_patients(patients: list[dict[str, Any]]) -> None:
    _write_json(PATIENTS_FILE, {"patients": patients})


def load_inferences() -> list[dict[str, Any]]:
    payload = _load_json(INFERENCE_FILE, {"inferences": []})
    return list(payload.get("inferences", []))


def save_inferences(inferences: list[dict[str, Any]]) -> None:
    _write_json(INFERENCE_FILE, {"inferences": inferences})


def _parse_age(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    value_str = str(value).strip()
    if not value_str:
        return None
    try:
        return int(value_str)
    except ValueError:
        return None


def _normalize_conditions(value: Any) -> list[str]:
    if isinstance(value, list):
        parts = value
    elif isinstance(value, str):
        parts = value.split(",")
    else:
        return []
    cleaned = [str(part).strip() for part in parts if str(part).strip()]
    return cleaned


def create_patient(payload: dict[str, Any]) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    return {
        "id": f"PAT-{uuid.uuid4().hex[:8].upper()}",
        "full_name": str(payload.get("full_name", "")).strip(),
        "age": _parse_age(payload.get("age")),
        "sex": str(payload.get("sex", "")).strip(),
        "diagnosis": str(payload.get("diagnosis", "")).strip(),
        "conditions": _normalize_conditions(payload.get("conditions")),
        "risk_level": str(payload.get("risk_level", "media")).strip() or "media",
        "notes": str(payload.get("notes", "")).strip(),
        "created_at": now,
        "updated_at": now,
        "last_inference_at": None,
        "last_prediction": None,
    }


def update_patient(patient: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    if "full_name" in payload:
        patient["full_name"] = str(payload.get("full_name", "")).strip()
    if "age" in payload:
        patient["age"] = _parse_age(payload.get("age"))
    if "sex" in payload:
        patient["sex"] = str(payload.get("sex", "")).strip()
    if "diagnosis" in payload:
        patient["diagnosis"] = str(payload.get("diagnosis", "")).strip()
    if "conditions" in payload:
        patient["conditions"] = _normalize_conditions(payload.get("conditions"))
    if "risk_level" in payload:
        patient["risk_level"] = str(payload.get("risk_level", "")).strip()
    if "notes" in payload:
        patient["notes"] = str(payload.get("notes", "")).strip()
    patient["updated_at"] = now
    return patient


def create_inference_record(
    image_ref: str,
    patient_id: str | None,
    inference: dict[str, Any],
    notes: str | None,
) -> dict[str, Any]:
    return {
        "id": f"INF-{uuid.uuid4().hex[:8].upper()}",
        "patient_id": patient_id,
        "image_ref": image_ref,
        "prediction": inference.get("prediction"),
        "confidence": inference.get("confidence"),
        "probabilities": inference.get("probabilities", {}),
        "predicted_at": datetime.now(timezone.utc).isoformat(),
        "notes": notes or "",
        "model_ref": MODEL_REF.as_posix(),
    }


def is_allowed_image(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_IMAGE_EXTENSIONS

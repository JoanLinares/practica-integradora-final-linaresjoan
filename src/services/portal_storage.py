from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_DIR = PROJECT_ROOT / "ml" / "data" / "uploads"
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def create_inference_record(
    image_ref: str,
    patient_id: str | None,
    inference: dict[str, Any],
    notes: str | None,
    clinical_support: dict[str, Any] | None = None,
) -> dict[str, Any]:
    support = dict(clinical_support or {})
    if inference.get("decision"):
        support["model_decision"] = inference.get("decision")
    if inference.get("candidate_prediction"):
        support["candidate_prediction"] = inference.get("candidate_prediction")
        support["candidate_confidence"] = inference.get("candidate_confidence")
    return {
        "id": f"INF-{uuid.uuid4().hex[:8].upper()}",
        "patient_id": patient_id,
        "image_ref": image_ref,
        "prediction": inference.get("prediction"),
        "display_prediction": inference.get("display_prediction"),
        "confidence": inference.get("confidence"),
        "candidate_prediction": inference.get("candidate_prediction"),
        "candidate_confidence": inference.get("candidate_confidence"),
        "probabilities": inference.get("probabilities", {}),
        "decision": inference.get("decision", {}),
        "clinical_priority": support.get("clinical_priority"),
        "clinical_support": support,
        "predicted_at": datetime.now(timezone.utc).isoformat(),
        "notes": notes or "",
        "model_ref": inference.get("model_path", ""),
    }


def is_allowed_image(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_IMAGE_EXTENSIONS

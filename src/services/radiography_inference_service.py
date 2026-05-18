from __future__ import annotations

from pathlib import Path
from typing import Any

from ml.models.radiography_classifier import (
    DISPLAY_LABELS,
    OUT_OF_SCOPE_LABEL,
    predict_radiography,
    resolve_project_path,
)


NORMAL_ACCEPTANCE_THRESHOLD = 0.5


def predict_radiography_from_file(
    image_ref: str | Path,
    model_path: str | Path | None = None,
) -> dict[str, Any]:
    image_path = resolve_project_path(image_ref)
    return _normalize_confident_normal(
        predict_radiography(image_path, model_path=model_path)
    )


def _normalize_confident_normal(prediction: dict[str, Any]) -> dict[str, Any]:
    if prediction.get("prediction") != OUT_OF_SCOPE_LABEL:
        return prediction
    if prediction.get("candidate_prediction") != "NORMAL":
        return prediction

    confidence = _float_or_none(prediction.get("candidate_confidence"))
    if confidence is None or confidence < NORMAL_ACCEPTANCE_THRESHOLD:
        return prediction

    normalized = dict(prediction)
    normalized["prediction"] = "NORMAL"
    normalized["display_prediction"] = DISPLAY_LABELS["NORMAL"]
    normalized["confidence"] = confidence
    normalized["decision"] = {
        "status": "accepted",
        "prediction": "NORMAL",
        "display_prediction": DISPLAY_LABELS["NORMAL"],
        "candidate_prediction": "NORMAL",
        "candidate_display_prediction": DISPLAY_LABELS["NORMAL"],
        "candidate_confidence": confidence,
        "runner_up": None,
        "runner_up_confidence": None,
        "margin": None,
        "reasons": [],
        "profile": {"status": "not_applied_confident_normal"},
        "message": "Clase NORMAL aceptada por confianza suficiente.",
    }
    return normalized


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

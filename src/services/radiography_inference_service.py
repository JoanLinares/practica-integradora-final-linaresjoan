from __future__ import annotations

from pathlib import Path
from typing import Any

from ml.models.radiography_classifier import (
    DEFAULT_MODEL_PATH,
    predict_radiography,
    resolve_project_path,
)


def predict_radiography_from_file(
    image_ref: str | Path,
    model_path: str | Path = DEFAULT_MODEL_PATH,
) -> dict[str, Any]:
    image_path = resolve_project_path(image_ref)
    return predict_radiography(image_path, model_path=model_path)

from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "model_artifacts"
    / "radiography_classifier"
    / "radiography_classifier.pkl"
)
LABELS = ("NORMAL", "PNEUMONIA", "COVID19")


def resolve_project_path(path_value: str | Path) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


def extract_image_features(image_path: str | Path, image_size: tuple[int, int] = (64, 64)) -> np.ndarray:
    path = resolve_project_path(image_path)

    with Image.open(path) as image:
        grayscale = ImageOps.grayscale(image).resize(image_size)
        pixels = np.asarray(grayscale, dtype=np.float32) / 255.0

    histogram, _ = np.histogram(pixels, bins=16, range=(0.0, 1.0), density=True)
    gradient_y, gradient_x = np.gradient(pixels)
    edges = np.sqrt((gradient_x**2) + (gradient_y**2))
    statistics = np.array(
        [
            pixels.mean(),
            pixels.std(),
            pixels.min(),
            pixels.max(),
            np.quantile(pixels, 0.25),
            np.quantile(pixels, 0.50),
            np.quantile(pixels, 0.75),
            edges.mean(),
            edges.std(),
        ],
        dtype=np.float32,
    )

    return np.concatenate(
        [
            pixels.reshape(-1),
            histogram.astype(np.float32),
            statistics,
        ]
    ).astype(np.float32)


def load_model_bundle(model_path: str | Path = DEFAULT_MODEL_PATH) -> dict[str, Any]:
    path = resolve_project_path(model_path)
    if not path.exists():
        raise FileNotFoundError(f"Trained model artifact not found: {path}")
    with path.open("rb") as file:
        return pickle.load(file)


def predict_radiography(
    image_path: str | Path,
    model_path: str | Path = DEFAULT_MODEL_PATH,
) -> dict[str, Any]:
    bundle = load_model_bundle(model_path)
    image_size = tuple(bundle.get("image_size", (64, 64)))
    labels = list(bundle.get("labels", LABELS))
    model = bundle["model"]

    features = extract_image_features(image_path, image_size=image_size).reshape(1, -1)
    predicted_label = str(model.predict(features)[0])

    probabilities: dict[str, float] = {}
    if hasattr(model, "predict_proba"):
        predicted_probabilities = model.predict_proba(features)[0]
        classes = [str(label) for label in model.classes_]
        probabilities = {
            label: round(float(predicted_probabilities[classes.index(label)]), 6)
            for label in labels
            if label in classes
        }

    confidence = probabilities.get(predicted_label)
    return {
        "prediction": predicted_label,
        "confidence": confidence,
        "probabilities": probabilities,
        "model_path": str(resolve_project_path(model_path)),
    }


def prediction_to_json(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=True, indent=2)

from __future__ import annotations

import json
import os
import pickle
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASELINE_MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "model_artifacts"
    / "radiography_classifier"
    / "radiography_classifier.pkl"
)
MLP_MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "model_artifacts"
    / "radiography_classifier_mlp"
    / "radiography_classifier.pkl"
)
CNN_MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "model_artifacts"
    / "radiography_classifier_cnn"
    / "radiography_classifier.h5"
)
BEST_MODEL_PATH = PROJECT_ROOT / "ml" / "model_artifacts" / "best_model.json"
LABELS = ("NORMAL", "PNEUMONIA", "COVID19")


def resolve_project_path(path_value: str | Path) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


def project_relative_ref(path_value: str | Path) -> str:
    path = resolve_project_path(path_value)
    try:
        return path.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(path)


def _default_model_path() -> Path:
    configured_path = os.getenv("RADIOGRAPHY_MODEL_PATH")
    if configured_path:
        return resolve_project_path(configured_path)
    best_model_path = _load_best_model_path()
    if best_model_path is not None and best_model_path.exists():
        return best_model_path
    if CNN_MODEL_PATH.exists():
        return CNN_MODEL_PATH
    if MLP_MODEL_PATH.exists():
        return MLP_MODEL_PATH
    return BASELINE_MODEL_PATH


def _load_best_model_path() -> Path | None:
    if not BEST_MODEL_PATH.exists():
        return None
    try:
        payload = json.loads(BEST_MODEL_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    model_path = None
    if isinstance(payload, dict):
        model_path = payload.get("model_path")
        if not model_path and isinstance(payload.get("artifacts"), dict):
            model_path = payload["artifacts"].get("model")
    if not model_path:
        return None
    return resolve_project_path(model_path)


DEFAULT_MODEL_PATH = _default_model_path()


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


def load_image_array_rgb(image_path: str | Path, image_size: tuple[int, int]) -> np.ndarray:
    path = resolve_project_path(image_path)
    with Image.open(path) as image:
        rgb_image = image.convert("RGB").resize(image_size)
        pixels = np.asarray(rgb_image, dtype=np.float32)
    return np.expand_dims(pixels, axis=0)


def load_model_bundle(model_path: str | Path | None = None) -> dict[str, Any]:
    path = resolve_project_path(model_path) if model_path is not None else _default_model_path()
    if not path.exists():
        raise FileNotFoundError(f"Trained model artifact not found: {path}")
    if path.suffix in {".keras", ".h5"}:
        from tensorflow import keras

        metrics_path = path.parent / "metrics.json"
        image_size = (128, 128)
        labels = list(LABELS)
        if metrics_path.exists():
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
            image_size = tuple(metrics.get("image_size", image_size))
            labels = list(metrics.get("labels", labels))

        return {
            "model": keras.models.load_model(path, compile=False),
            "labels": labels,
            "image_size": image_size,
            "model_format": "keras",
        }
    with path.open("rb") as file:
        bundle = pickle.load(file)
    bundle["model_format"] = "pickle"
    return bundle


def predict_radiography(
    image_path: str | Path,
    model_path: str | Path | None = None,
) -> dict[str, Any]:
    selected_model_path = (
        resolve_project_path(model_path)
        if model_path is not None
        else _default_model_path()
    )
    bundle = load_model_bundle(selected_model_path)
    image_size = tuple(bundle.get("image_size", (64, 64)))
    labels = list(bundle.get("labels", LABELS))
    model = bundle["model"]

    if bundle.get("model_format") == "keras":
        image_batch = load_image_array_rgb(image_path, image_size=image_size)
        predicted_probabilities = model.predict(image_batch, verbose=0)[0]
        predicted_index = int(np.argmax(predicted_probabilities))
        predicted_label = labels[predicted_index]
        probabilities = {
            label: round(float(predicted_probabilities[index]), 6)
            for index, label in enumerate(labels)
        }
    else:
        features = extract_image_features(image_path, image_size=image_size).reshape(1, -1)
        predicted_label = str(model.predict(features)[0])

        probabilities = {}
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
        "model_path": project_relative_ref(selected_model_path),
    }


def prediction_to_json(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=True, indent=2)

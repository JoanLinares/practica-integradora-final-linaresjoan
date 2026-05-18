from __future__ import annotations

import json
import os
import pickle
from functools import lru_cache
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
PATHOLOGY_LABELS = ("PNEUMONIA", "COVID19")
OUT_OF_SCOPE_LABEL = "ANOMALIA_NO_CUBIERTA"
DISPLAY_LABELS = {
    "NORMAL": "Normal",
    "PNEUMONIA": "Neumonia",
    "COVID19": "COVID-19",
    OUT_OF_SCOPE_LABEL: "Anomalia no cubierta",
}

DEFAULT_DECISION_POLICY = {
    "enabled": True,
    "out_of_scope_label": OUT_OF_SCOPE_LABEL,
    "normal_min_confidence": 0.5,
    "pneumonia_rescue_min_confidence": 0.2,
    "pathology_min_confidence": {
        "PNEUMONIA": 0.65,
        "COVID19": 0.75,
    },
    "normal_rejected_pathology_min_confidence": {
        "PNEUMONIA": 0.12,
        "COVID19": 0.20,
    },
    "pathology_min_margin": 0.12,
    "normal_low_confidence_abnormal_signal": 0.35,
    "profile_calibration": None,
}

ENSEMBLE_CNN_WEIGHT = 0.6
ENSEMBLE_PNEUMONIA_ANY_THRESHOLD = 0.35
ENSEMBLE_PNEUMONIA_AVG_THRESHOLD = 0.20
ENSEMBLE_STRONG_NORMAL_THRESHOLD = 0.95
ENSEMBLE_STRONG_COVID_THRESHOLD = 0.88
ENSEMBLE_STRONG_PNEUMONIA_THRESHOLD = 0.35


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


def extract_image_profile(
    image_path: str | Path,
    image_size: tuple[int, int] = (64, 64),
) -> np.ndarray:
    path = resolve_project_path(image_path)

    with Image.open(path) as image:
        grayscale = ImageOps.grayscale(image).resize(image_size)
        pixels = np.asarray(grayscale, dtype=np.float32) / 255.0

    histogram, _ = np.histogram(pixels, bins=24, range=(0.0, 1.0), density=True)
    gradient_y, gradient_x = np.gradient(pixels)
    edges = np.sqrt((gradient_x**2) + (gradient_y**2))
    height, width = pixels.shape
    center = pixels[height // 4 : (height * 3) // 4, width // 4 : (width * 3) // 4]
    statistics = np.array(
        [
            pixels.mean(),
            pixels.std(),
            pixels.min(),
            pixels.max(),
            np.quantile(pixels, 0.10),
            np.quantile(pixels, 0.25),
            np.quantile(pixels, 0.50),
            np.quantile(pixels, 0.75),
            np.quantile(pixels, 0.90),
            edges.mean(),
            edges.std(),
            edges.max(),
            center.mean() if center.size else pixels.mean(),
            center.std() if center.size else pixels.std(),
        ],
        dtype=np.float32,
    )
    return np.concatenate([histogram.astype(np.float32), statistics]).astype(np.float32)


def load_image_array_rgb(image_path: str | Path, image_size: tuple[int, int]) -> np.ndarray:
    path = resolve_project_path(image_path)
    with Image.open(path) as image:
        rgb_image = image.convert("RGB").resize(image_size)
        pixels = np.asarray(rgb_image, dtype=np.float32)
    return np.expand_dims(pixels, axis=0)


@lru_cache(maxsize=4)
def _load_model_bundle_cached(path_key: str) -> dict[str, Any]:
    return _load_model_bundle_from_path(Path(path_key))


def load_model_bundle(model_path: str | Path | None = None) -> dict[str, Any]:
    path = resolve_project_path(model_path) if model_path is not None else _default_model_path()
    return _load_model_bundle_cached(str(path))


def _load_model_bundle_from_path(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Trained model artifact not found: {path}")
    if path.suffix in {".keras", ".h5"}:
        from tensorflow import keras

        metrics_path = path.parent / "metrics.json"
        image_size = (128, 128)
        labels = list(LABELS)
        metrics: dict[str, Any] = {}
        if metrics_path.exists():
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
            image_size = tuple(metrics.get("image_size", image_size))
            labels = list(metrics.get("labels", labels))

        return {
            "model": keras.models.load_model(path, compile=False),
            "labels": labels,
            "image_size": image_size,
            "metrics": metrics,
            "decision_policy": metrics.get("decision_policy", {}),
            "model_format": "keras",
        }
    with path.open("rb") as file:
        bundle = pickle.load(file)
    bundle["model_format"] = "pickle"
    if "decision_policy" not in bundle:
        metrics = bundle.get("metrics", {})
        if isinstance(metrics, dict):
            bundle["decision_policy"] = metrics.get("decision_policy", {})
    return bundle


def predict_radiography(
    image_path: str | Path,
    model_path: str | Path | None = None,
) -> dict[str, Any]:
    if model_path is None and CNN_MODEL_PATH.exists() and MLP_MODEL_PATH.exists():
        return _predict_radiography_ensemble(image_path)

    selected_model_path = (
        resolve_project_path(model_path)
        if model_path is not None
        else _default_model_path()
    )
    bundle = load_model_bundle(selected_model_path)
    probabilities, candidate_label = _predict_bundle_probabilities(image_path, bundle)
    decision = _apply_decision_policy(
        image_path=image_path,
        candidate_label=candidate_label,
        probabilities=probabilities,
        bundle=bundle,
    )
    return _prediction_response(
        selected_model_path=selected_model_path,
        candidate_label=candidate_label,
        probabilities=probabilities,
        decision=decision,
    )


def _predict_bundle_probabilities(
    image_path: str | Path,
    bundle: dict[str, Any],
) -> tuple[dict[str, float], str]:
    image_size = tuple(bundle.get("image_size", (64, 64)))
    labels = list(bundle.get("labels", LABELS))
    model = bundle["model"]

    if bundle.get("model_format") == "keras":
        image_batch = load_image_array_rgb(image_path, image_size=image_size)
        predicted_probabilities = model.predict(image_batch, verbose=0)[0]
        predicted_index = int(np.argmax(predicted_probabilities))
        candidate_label = labels[predicted_index]
        probabilities = {
            label: round(float(predicted_probabilities[index]), 6)
            for index, label in enumerate(labels)
        }
    else:
        features = extract_image_features(image_path, image_size=image_size).reshape(1, -1)
        candidate_label = str(model.predict(features)[0])

        probabilities = {}
        if hasattr(model, "predict_proba"):
            predicted_probabilities = model.predict_proba(features)[0]
            classes = [str(label) for label in model.classes_]
            probabilities = {
                label: round(float(predicted_probabilities[classes.index(label)]), 6)
                for label in labels
                if label in classes
            }

    return probabilities, candidate_label


def _predict_radiography_ensemble(image_path: str | Path) -> dict[str, Any]:
    cnn_bundle = load_model_bundle(CNN_MODEL_PATH)
    mlp_bundle = load_model_bundle(MLP_MODEL_PATH)
    cnn_probabilities, cnn_candidate = _predict_bundle_probabilities(image_path, cnn_bundle)
    mlp_probabilities, mlp_candidate = _predict_bundle_probabilities(image_path, mlp_bundle)
    probabilities = _weighted_probabilities(cnn_probabilities, mlp_probabilities)
    top_label, _top_confidence = _top_probability_label(probabilities)
    candidate_label = top_label or cnn_candidate
    decision = _ensemble_decision_payload(
        probabilities=probabilities,
        cnn_probabilities=cnn_probabilities,
        mlp_probabilities=mlp_probabilities,
        candidate_label=candidate_label,
        cnn_candidate=cnn_candidate,
        mlp_candidate=mlp_candidate,
    )
    response = _prediction_response(
        selected_model_path="ensemble:cnn+mlp",
        candidate_label=candidate_label,
        probabilities=probabilities,
        decision=decision,
    )
    response["model_path"] = "ensemble:cnn+mlp"
    response["ensemble"] = {
        "cnn_model_path": project_relative_ref(CNN_MODEL_PATH),
        "mlp_model_path": project_relative_ref(MLP_MODEL_PATH),
        "cnn_weight": ENSEMBLE_CNN_WEIGHT,
        "cnn_candidate": cnn_candidate,
        "mlp_candidate": mlp_candidate,
        "cnn_probabilities": cnn_probabilities,
        "mlp_probabilities": mlp_probabilities,
    }
    return response


def _weighted_probabilities(
    cnn_probabilities: dict[str, float],
    mlp_probabilities: dict[str, float],
) -> dict[str, float]:
    mlp_weight = 1.0 - ENSEMBLE_CNN_WEIGHT
    values = {
        label: (
            ENSEMBLE_CNN_WEIGHT * float(cnn_probabilities.get(label, 0.0))
            + mlp_weight * float(mlp_probabilities.get(label, 0.0))
        )
        for label in LABELS
    }
    total = sum(values.values())
    if total > 0:
        values = {label: value / total for label, value in values.items()}
    return {label: round(float(value), 6) for label, value in values.items()}


def _prediction_response(
    selected_model_path: str | Path,
    candidate_label: str,
    probabilities: dict[str, float],
    decision: dict[str, Any],
) -> dict[str, Any]:
    predicted_label = str(decision["prediction"])
    response_probabilities = decision.get("probabilities")
    if not isinstance(response_probabilities, dict):
        response_probabilities = probabilities
    confidence = response_probabilities.get(predicted_label)
    if predicted_label == OUT_OF_SCOPE_LABEL:
        confidence = None
    response = {
        "prediction": predicted_label,
        "display_prediction": DISPLAY_LABELS.get(predicted_label, predicted_label),
        "confidence": confidence,
        "candidate_prediction": candidate_label,
        "candidate_display_prediction": DISPLAY_LABELS.get(candidate_label, candidate_label),
        "candidate_confidence": response_probabilities.get(candidate_label),
        "probabilities": response_probabilities,
        "decision": decision,
        "model_path": (
            selected_model_path
            if isinstance(selected_model_path, str) and selected_model_path.startswith("ensemble:")
            else project_relative_ref(selected_model_path)
        ),
    }
    if response_probabilities != probabilities:
        response["raw_probabilities"] = probabilities
    return response


def _ensemble_decision_payload(
    probabilities: dict[str, float],
    cnn_probabilities: dict[str, float],
    mlp_probabilities: dict[str, float],
    candidate_label: str,
    cnn_candidate: str,
    mlp_candidate: str,
) -> dict[str, Any]:
    pneumonia_signal = max(
        float(probabilities.get("PNEUMONIA", 0.0)),
        float(cnn_probabilities.get("PNEUMONIA", 0.0)),
        float(mlp_probabilities.get("PNEUMONIA", 0.0)),
    )
    normal = float(probabilities.get("NORMAL", 0.0))
    covid = float(probabilities.get("COVID19", 0.0))
    pneumonia = float(probabilities.get("PNEUMONIA", 0.0))

    if (
        pneumonia_signal >= ENSEMBLE_PNEUMONIA_ANY_THRESHOLD
        or pneumonia >= ENSEMBLE_PNEUMONIA_AVG_THRESHOLD
    ):
        if not (
            normal >= ENSEMBLE_STRONG_NORMAL_THRESHOLD
            and pneumonia_signal < ENSEMBLE_STRONG_PNEUMONIA_THRESHOLD
        ) and not (
            covid >= ENSEMBLE_STRONG_COVID_THRESHOLD
            and pneumonia_signal < ENSEMBLE_STRONG_PNEUMONIA_THRESHOLD
        ):
            final_probabilities = _probabilities_with_forced_top(probabilities, "PNEUMONIA")
            return _decision_payload(
                "accepted",
                "PNEUMONIA",
                candidate_label,
                _probability_details(final_probabilities, "PNEUMONIA"),
                ["ensemble_pneumonia_rescue"],
                {
                    "status": "ensemble",
                    "cnn_candidate": cnn_candidate,
                    "mlp_candidate": mlp_candidate,
                    "pneumonia_signal": round(pneumonia_signal, 6),
                },
                probabilities=final_probabilities,
            )

    top_label, top_confidence = _top_probability_label(probabilities)
    if top_label is not None and top_confidence is not None and top_confidence > 0:
        return _decision_payload(
            "accepted",
            top_label,
            candidate_label,
            _probability_details(probabilities, top_label),
            ["ensemble_weighted_probability"],
            {
                "status": "ensemble",
                "cnn_candidate": cnn_candidate,
                "mlp_candidate": mlp_candidate,
            },
        )
    return _decision_payload(
        "out_of_scope",
        OUT_OF_SCOPE_LABEL,
        candidate_label,
        _probability_details(probabilities, candidate_label),
        ["no_valid_class_probability"],
        {"status": "ensemble"},
    )


def _apply_decision_policy(
    image_path: str | Path,
    candidate_label: str,
    probabilities: dict[str, float],
    bundle: dict[str, Any],
) -> dict[str, Any]:
    pneumonia_rescue = _pneumonia_rescue_label(probabilities, bundle)
    if pneumonia_rescue is not None:
        return _decision_payload(
            "accepted",
            "PNEUMONIA",
            candidate_label,
            _probability_details(probabilities, "PNEUMONIA"),
            ["pneumonia_rescue_probability"],
            {"status": "not_applied_known_class_probabilities"},
        )

    top_label, top_confidence = _top_probability_label(probabilities)
    if top_label is not None and top_confidence is not None and top_confidence > 0:
        reasons = []
        if top_label != candidate_label:
            reasons.append("top_probability_selected")
        return _decision_payload(
            "accepted",
            top_label,
            candidate_label,
            _probability_details(probabilities, top_label),
            reasons,
            {"status": "not_applied_known_class_probabilities"},
        )

    details = _probability_details(probabilities, candidate_label)
    return _decision_payload(
        "out_of_scope",
        OUT_OF_SCOPE_LABEL,
        candidate_label,
        details,
        ["no_valid_class_probability"],
        {"status": "unavailable"},
    )


def _merged_decision_policy(policy: Any) -> dict[str, Any]:
    merged = dict(DEFAULT_DECISION_POLICY)
    if isinstance(policy, dict):
        for key, value in policy.items():
            if key == "pathology_min_confidence" and isinstance(value, dict):
                nested = dict(merged["pathology_min_confidence"])
                nested.update(value)
                merged[key] = nested
            else:
                merged[key] = value
    return merged


def _probability_details(probabilities: dict[str, float], candidate_label: str) -> dict[str, Any]:
    sorted_items = sorted(
        ((label, float(value)) for label, value in probabilities.items()),
        key=lambda item: item[1],
        reverse=True,
    )
    candidate_confidence = probabilities.get(candidate_label)
    runner_up = sorted_items[1] if len(sorted_items) > 1 else None
    margin = None
    if sorted_items:
        top_value = float(sorted_items[0][1])
        second_value = float(runner_up[1]) if runner_up else 0.0
        margin = round(top_value - second_value, 6)
    return {
        "candidate": candidate_label,
        "candidate_confidence": (
            round(float(candidate_confidence), 6) if candidate_confidence is not None else None
        ),
        "runner_up": runner_up[0] if runner_up else None,
        "runner_up_confidence": round(float(runner_up[1]), 6) if runner_up else None,
        "margin": margin,
    }


def _top_probability_label(probabilities: dict[str, float]) -> tuple[str | None, float | None]:
    candidates = [
        (label, float(probabilities.get(label, 0.0)))
        for label in LABELS
        if label in probabilities
    ]
    if not candidates:
        return None, None
    return max(candidates, key=lambda item: item[1])


def _pneumonia_rescue_label(
    probabilities: dict[str, float],
    bundle: dict[str, Any],
) -> str | None:
    pneumonia = float(probabilities.get("PNEUMONIA", 0.0))
    normal = float(probabilities.get("NORMAL", 0.0))
    covid = float(probabilities.get("COVID19", 0.0))
    if pneumonia <= 0:
        return None

    policy = _merged_decision_policy(bundle.get("decision_policy"))
    min_confidence = float(policy.get("pneumonia_rescue_min_confidence", 0.2))
    if pneumonia < min_confidence:
        return None

    if pneumonia >= normal and pneumonia >= covid:
        return "PNEUMONIA"

    if normal >= 0.85 and pneumonia < 0.35:
        return None

    if covid >= 0.75 and pneumonia < 0.35:
        return None

    return "PNEUMONIA"


def _profile_decision(
    image_path: str | Path,
    candidate_label: str,
    policy: dict[str, Any],
) -> dict[str, Any]:
    calibration = policy.get("profile_calibration")
    if not isinstance(calibration, dict):
        return {"status": "unavailable"}
    classes = calibration.get("classes")
    if not isinstance(classes, dict) or candidate_label not in classes:
        return {"status": "unavailable"}

    try:
        image_size_value = calibration.get("image_size", [64, 64])
        image_size = (int(image_size_value[0]), int(image_size_value[1]))
        profile = extract_image_profile(image_path, image_size=image_size)
        mean = np.asarray(calibration.get("feature_mean"), dtype=np.float32)
        scale = np.asarray(calibration.get("feature_scale"), dtype=np.float32)
        scale = np.where(scale <= 1e-6, 1.0, scale)
        profile_z = (profile - mean) / scale
        class_profile = classes[candidate_label]
        centroid = np.asarray(class_profile.get("centroid"), dtype=np.float32)
        threshold = float(class_profile.get("distance_threshold"))
        distance = float(np.linalg.norm(profile_z - centroid))
    except Exception as exc:
        return {"status": "failed", "reason": exc.__class__.__name__}

    result = {
        "status": "accepted",
        "distance": round(distance, 6),
        "distance_threshold": round(threshold, 6),
    }
    if distance > threshold:
        result["status"] = "out_of_scope"
        result["reason"] = "profile_distance_above_threshold"
    return result


def _abnormal_signal(probabilities: dict[str, float]) -> float:
    return round(float(sum(float(probabilities.get(label, 0.0)) for label in PATHOLOGY_LABELS)), 6)


def _decision_payload(
    status: str,
    prediction: str,
    candidate_label: str,
    details: dict[str, Any],
    reasons: list[str],
    profile_result: dict[str, Any] | None = None,
    probabilities: dict[str, float] | None = None,
) -> dict[str, Any]:
    message = (
        "Clase aceptada por la politica de decision."
        if status == "accepted"
        else (
            "La imagen no encaja como Normal y se muestra la clase patologica mas compatible "
            "con baja confianza; requiere revision clinica humana."
            if status == "review_required"
            else (
                "La imagen queda fuera del alcance fiable del clasificador; no se diagnostica la "
                "causa concreta y requiere revision clinica humana."
            )
        )
    )
    payload = {
        "status": status,
        "prediction": prediction,
        "display_prediction": DISPLAY_LABELS.get(prediction, prediction),
        "candidate_prediction": candidate_label,
        "candidate_display_prediction": DISPLAY_LABELS.get(candidate_label, candidate_label),
        "candidate_confidence": details.get("candidate_confidence"),
        "runner_up": details.get("runner_up"),
        "runner_up_confidence": details.get("runner_up_confidence"),
        "margin": details.get("margin"),
        "reasons": reasons,
        "profile": profile_result or {"status": "unavailable"},
        "message": message,
    }
    if probabilities is not None:
        payload["probabilities"] = probabilities
    return payload


def _probabilities_with_forced_top(
    probabilities: dict[str, float],
    forced_label: str,
) -> dict[str, float]:
    values = {label: max(float(probabilities.get(label, 0.0)), 0.0) for label in LABELS}
    top_value = max(values.values()) if values else 0.0
    forced_value = max(values.get(forced_label, 0.0), top_value)
    forced_value = min(max(forced_value, 0.0), 0.99)
    other_labels = [label for label in LABELS if label != forced_label]
    other_total = sum(values[label] for label in other_labels)

    adjusted = {forced_label: forced_value}
    if other_total <= 0:
        share = (1.0 - forced_value) / max(len(other_labels), 1)
        for label in other_labels:
            adjusted[label] = share
    else:
        remaining = 1.0 - forced_value
        for label in other_labels:
            adjusted[label] = remaining * (values[label] / other_total)

    return {label: round(float(adjusted.get(label, 0.0)), 6) for label in LABELS}


def prediction_to_json(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=True, indent=2)

from __future__ import annotations

import argparse
import json
import pickle
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_class_weight


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.models.label_encoded_classifier import LabelEncodedClassifier
from ml.models.radiography_classifier import (
    LABELS,
    OUT_OF_SCOPE_LABEL,
    extract_image_features,
    extract_image_profile,
    project_relative_ref,
    resolve_project_path,
)


DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "ml" / "data" / "processed" / "manifest_clean.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "ml" / "model_artifacts" / "radiography_classifier"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_manifest(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Manifest not found: {path}. Run the data pipeline before training the model."
        )

    dataframe = pd.read_csv(path)
    required_columns = {"source_path", "split", "raw_label"}
    missing_columns = required_columns.difference(dataframe.columns)
    if missing_columns:
        raise ValueError(f"Manifest is missing required columns: {sorted(missing_columns)}")

    dataframe = dataframe[dataframe["raw_label"].isin(LABELS)].copy()
    dataframe["source_path"] = dataframe["source_path"].map(
        lambda value: str(resolve_project_path(value))
    )
    return dataframe


def _extract_dataset(
    dataframe: pd.DataFrame,
    image_size: tuple[int, int],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str]]:
    features: list[np.ndarray] = []
    labels: list[str] = []
    splits: list[str] = []
    skipped: list[str] = []

    for row_number, row in enumerate(dataframe.itertuples(index=False), start=1):
        image_path = Path(str(row.source_path))
        try:
            features.append(extract_image_features(image_path, image_size=image_size))
            labels.append(str(row.raw_label))
            splits.append(str(row.split).lower())
        except Exception as exc:
            skipped.append(f"{image_path}: {exc.__class__.__name__}")

        if row_number % 500 == 0:
            print(f"[features] processed {row_number}/{len(dataframe)} images")

    if not features:
        raise ValueError("No valid images were available to train the model.")

    return (
        np.vstack(features).astype(np.float32),
        np.asarray(labels),
        np.asarray(splits),
        skipped,
    )


def _safe_cv_folds(labels: np.ndarray, requested: int) -> tuple[int, str | None]:
    if requested <= 1:
        return 0, "cv_folds_disabled"
    _, counts = np.unique(labels, return_counts=True)
    if counts.size == 0:
        return 0, "cv_folds_no_labels"
    min_count = int(counts.min())
    folds = min(requested, min_count)
    if folds < 2:
        return 0, "cv_folds_insufficient_class_samples"
    return folds, None


def _summarize_cv_scores(values: np.ndarray) -> dict[str, float]:
    return {
        "mean": round(float(np.mean(values)), 6),
        "std": round(float(np.std(values)), 6),
    }


def _cross_validate_sklearn(
    model: Pipeline,
    x_train: np.ndarray,
    y_train: np.ndarray,
    cv_folds: int,
    random_state: int,
) -> dict[str, object]:
    folds_used, reason = _safe_cv_folds(y_train, cv_folds)
    summary: dict[str, object] = {
        "folds_requested": int(cv_folds),
        "folds_used": int(folds_used),
    }
    if folds_used < 2:
        summary["status"] = "skipped"
        summary["reason"] = reason
        return summary

    cv = StratifiedKFold(
        n_splits=folds_used,
        shuffle=True,
        random_state=random_state,
    )
    scoring = {
        "accuracy": "accuracy",
        "balanced_accuracy": "balanced_accuracy",
        "f1_macro": "f1_macro",
        "f1_weighted": "f1_weighted",
    }
    try:
        scores = cross_validate(
            model,
            x_train,
            y_train,
            cv=cv,
            scoring=scoring,
            n_jobs=1,
        )
    except Exception as exc:
        summary["status"] = "failed"
        summary["reason"] = exc.__class__.__name__
        return summary

    summary["status"] = "completed"
    summary["metrics"] = {
        "accuracy": _summarize_cv_scores(scores["test_accuracy"]),
        "balanced_accuracy": _summarize_cv_scores(scores["test_balanced_accuracy"]),
        "f1_macro": _summarize_cv_scores(scores["test_f1_macro"]),
        "f1_weighted": _summarize_cv_scores(scores["test_f1_weighted"]),
    }
    return summary


def _sample_weights_for_labels(labels: np.ndarray) -> np.ndarray:
    classes = np.unique(labels)
    weights = compute_class_weight("balanced", classes=classes, y=labels)
    weight_by_class = {label: weight for label, weight in zip(classes, weights, strict=True)}
    return np.asarray([weight_by_class[label] for label in labels], dtype=np.float32)


def _class_weight_dict(label_ids: np.ndarray) -> dict[int, float]:
    classes = np.unique(label_ids)
    weights = compute_class_weight("balanced", classes=classes, y=label_ids)
    return {int(label): float(weight) for label, weight in zip(classes, weights, strict=True)}


def _build_decision_policy(
    train_dataframe: pd.DataFrame,
    profile_size: tuple[int, int] = (64, 64),
) -> dict[str, object]:
    profiles: list[np.ndarray] = []
    labels: list[str] = []
    skipped: list[str] = []

    for row in train_dataframe.itertuples(index=False):
        image_path = Path(str(row.source_path))
        try:
            profiles.append(extract_image_profile(image_path, image_size=profile_size))
            labels.append(str(row.raw_label))
        except Exception as exc:
            skipped.append(f"{image_path}: {exc.__class__.__name__}")

    policy: dict[str, object] = {
        "version": 1,
        "enabled": True,
        "out_of_scope_label": OUT_OF_SCOPE_LABEL,
        "normal_min_confidence": 0.5,
        "pathology_min_confidence": {
            "PNEUMONIA": 0.65,
            "COVID19": 0.75,
        },
        "pathology_min_margin": 0.12,
        "normal_low_confidence_abnormal_signal": 0.35,
    }
    if not profiles:
        policy["profile_calibration"] = None
        policy["profile_calibration_status"] = "skipped_no_profiles"
        return policy

    profile_matrix = np.vstack(profiles).astype(np.float32)
    feature_mean = profile_matrix.mean(axis=0)
    feature_scale = profile_matrix.std(axis=0)
    feature_scale = np.where(feature_scale <= 1e-6, 1.0, feature_scale)
    profile_z = (profile_matrix - feature_mean) / feature_scale
    label_array = np.asarray(labels)

    classes: dict[str, object] = {}
    for label in LABELS:
        mask = label_array == label
        if not mask.any():
            continue
        class_profiles = profile_z[mask]
        centroid = class_profiles.mean(axis=0)
        distances = np.linalg.norm(class_profiles - centroid, axis=1)
        threshold = float(np.quantile(distances, 0.975))
        classes[label] = {
            "centroid": [round(float(value), 6) for value in centroid],
            "distance_threshold": round(max(threshold, 1e-6), 6),
            "distance_mean": round(float(distances.mean()), 6),
            "distance_std": round(float(distances.std()), 6),
            "samples": int(mask.sum()),
        }

    policy["profile_calibration"] = {
        "status": "completed",
        "image_size": list(profile_size),
        "feature_mean": [round(float(value), 6) for value in feature_mean],
        "feature_scale": [round(float(value), 6) for value in feature_scale],
        "classes": classes,
        "skipped_images": int(len(skipped)),
    }
    return policy


def _build_model(random_state: int, model_kind: str) -> Pipeline:
    if model_kind == "mlp":
        classifier = LabelEncodedClassifier(
            MLPClassifier(
                hidden_layer_sizes=(128, 64),
                activation="relu",
                solver="adam",
                alpha=0.0005,
                batch_size=32,
                learning_rate_init=0.001,
                max_iter=80,
                early_stopping=True,
                validation_fraction=0.15,
                n_iter_no_change=8,
                random_state=random_state,
                verbose=False,
            )
        )
    elif model_kind == "baseline":
        classifier = SGDClassifier(
            loss="log_loss",
            penalty="l2",
            alpha=0.0001,
            max_iter=1200,
            tol=0.001,
            class_weight="balanced",
            random_state=random_state,
            n_jobs=1,
        )
    elif model_kind == "cnn":
        raise ValueError("CNN models are built with TensorFlow, not scikit-learn pipelines.")
    else:
        raise ValueError(f"Unsupported model kind: {model_kind}")

    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("classifier", classifier),
        ]
    )


def _fit_model(model: Pipeline, x_train: np.ndarray, y_train: np.ndarray, model_kind: str) -> None:
    if model_kind == "mlp":
        model.fit(x_train, y_train, classifier__sample_weight=_sample_weights_for_labels(y_train))
        return

    model.fit(x_train, y_train)


def _model_description(model_kind: str) -> tuple[str, str]:
    if model_kind == "cnn":
        return (
            "Keras convolutional neural network",
            (
                "Se utiliza una CNN con bloques Conv2D, MaxPooling2D, Dropout, capa densa "
                "con ReLU y salida Softmax para clasificacion multiclase."
            ),
        )

    if model_kind == "mlp":
        return (
            "MLPClassifier neural network",
            (
                "Se utiliza una red neuronal multicapa de tipo MLP con capas densas 128 -> 64, "
                "activacion ReLU, optimizador Adam y parada temprana sobre validacion interna."
            ),
        )

    return (
        "SGDClassifier logistic baseline",
        (
            "Se utiliza un clasificador lineal `SGDClassifier` con perdida logistica sobre "
            "caracteristicas extraidas de cada imagen: pixeles normalizados en escala de grises, "
            "histograma de intensidad y estadisticos de textura basados en gradientes."
        ),
    )


def _write_model_card(
    path: Path,
    metrics: dict[str, object],
    image_size: tuple[int, int],
) -> None:
    _, model_text = _model_description(str(metrics["model_kind"]))
    color_mode = (
        "RGB de 3 canales para evitar problemas de decodificacion en formatos mixtos"
        if metrics["model_kind"] == "cnn"
        else "escala de grises"
    )
    cross_validation = metrics.get("cross_validation", {})
    cv_section = "No disponible."
    if isinstance(cross_validation, dict):
        status = cross_validation.get("status")
        if status == "completed":
            cv_metrics = cross_validation.get("metrics", {})
            lines: list[str] = []
            for key, label in (
                ("accuracy", "Accuracy"),
                ("balanced_accuracy", "Balanced accuracy"),
                ("f1_macro", "F1 macro"),
                ("f1_weighted", "F1 weighted"),
            ):
                metric = cv_metrics.get(key) if isinstance(cv_metrics, dict) else None
                if isinstance(metric, dict):
                    lines.append(
                        f"- {label}: `{metric.get('mean')}` +/- `{metric.get('std')}`."
                    )
            if lines:
                cv_section = "\n".join(lines)
        elif status == "skipped":
            reason = cross_validation.get("reason", "no disponible")
            cv_section = f"Validacion cruzada no disponible ({reason})."
        elif status == "failed":
            reason = cross_validation.get("reason", "error")
            cv_section = f"Validacion cruzada fallo ({reason})."
    content = f"""# Modelo de IA: clasificador de radiografias

## Problema resuelto

Clasificacion multiclase de radiografias de torax en `NORMAL`, `PNEUMONIA` y `COVID19`.

## Modelo seleccionado

{model_text}

## Justificacion

Este enfoque permite validar de extremo a extremo el flujo de IA con artefactos reproducibles. Para
imagenes medicas, la CNN es la arquitectura natural porque conserva la estructura espacial. El MLP
se mantiene como comparativa ligera y fallback operativo.

## Preparacion de entrada

- Tamano de imagen para el modelo: `{image_size[0]}x{image_size[1]}`.
- Color: {color_mode}.
- Escalado de pixeles: rango `0..1`.
- Particion: entrenamiento con `train` y evaluacion con `test`.
- Politica de decision: las clases patologicas requieren confianza y separacion suficientes; si la
  evidencia no alcanza el umbral se devuelve `ANOMALIA_NO_CUBIERTA`.

## Resultados

- Accuracy: `{metrics["accuracy"]}`.
- Balanced accuracy: `{metrics["balanced_accuracy"]}`.
- F1 macro: `{metrics["f1_macro"]}`.
- F1 weighted: `{metrics["f1_weighted"]}`.

## Validacion cruzada

{cv_section}

## Limitaciones

El modelo no sustituye una validacion clinica. Para produccion sanitaria seria recomendable
compararlo con una CNN o transfer learning, revisar sesgos del dataset y realizar validacion
externa con datos hospitalarios reales. La salida `ANOMALIA_NO_CUBIERTA` no diagnostica cancer ni
otras patologias; solo evita forzar COVID19/PNEUMONIA cuando el modelo no tiene evidencia fiable.
"""
    path.write_text(content, encoding="utf-8")


def _split_manifest_dataframe(dataframe: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    train_dataframe = dataframe[dataframe["split"].str.lower() == "train"].copy()
    test_dataframe = dataframe[dataframe["split"].str.lower() == "test"].copy()
    if train_dataframe.empty or test_dataframe.empty:
        raise ValueError("The manifest must contain both train and test splits.")
    return train_dataframe, test_dataframe


def _make_cnn_dataset(
    paths: list[str],
    label_ids: np.ndarray,
    image_size: tuple[int, int],
    batch_size: int,
    shuffle: bool,
    random_state: int,
):
    import tensorflow as tf

    dataset = tf.data.Dataset.from_tensor_slices((paths, label_ids.astype(np.int32)))
    if shuffle:
        dataset = dataset.shuffle(
            buffer_size=len(paths),
            seed=random_state,
            reshuffle_each_iteration=True,
        )

    def load_image(path, label):
        content = tf.io.read_file(path)
        image = tf.image.decode_image(content, channels=3, expand_animations=False)
        image.set_shape([None, None, 3])
        image = tf.image.resize(image, image_size)
        return image, label

    return (
        dataset.map(load_image, num_parallel_calls=tf.data.AUTOTUNE)
        .batch(batch_size)
        .prefetch(tf.data.AUTOTUNE)
    )


def _build_cnn_model(image_size: tuple[int, int], class_count: int):
    from tensorflow import keras
    from tensorflow.keras import layers

    data_augmentation = keras.Sequential(
        [
            layers.RandomRotation(0.03),
            layers.RandomZoom(0.05),
        ],
        name="data_augmentation",
    )

    model = keras.Sequential(
        [
            layers.Input(shape=(image_size[0], image_size[1], 3)),
            layers.Rescaling(1.0 / 255.0),
            data_augmentation,
            layers.Conv2D(32, (3, 3), activation="relu"),
            layers.MaxPooling2D((2, 2)),
            layers.Dropout(0.25),
            layers.Conv2D(64, (3, 3), activation="relu"),
            layers.MaxPooling2D((2, 2)),
            layers.Dropout(0.25),
            layers.Flatten(),
            layers.Dense(64, activation="relu"),
            layers.Dropout(0.5),
            layers.Dense(class_count, activation="softmax"),
        ]
    )
    model.compile(
        optimizer="adam",
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def _cross_validate_cnn(
    dataframe: pd.DataFrame,
    image_size: tuple[int, int],
    batch_size: int,
    random_state: int,
    epochs: int,
    cv_folds: int,
) -> dict[str, object]:
    from tensorflow import keras

    folds_used, reason = _safe_cv_folds(dataframe["raw_label"].to_numpy(), cv_folds)
    summary: dict[str, object] = {
        "folds_requested": int(cv_folds),
        "folds_used": int(folds_used),
        "epochs": int(epochs),
        "batch_size": int(batch_size),
    }
    if folds_used < 2:
        summary["status"] = "skipped"
        summary["reason"] = reason
        return summary

    label_to_id = {label: index for index, label in enumerate(LABELS)}
    id_to_label = {index: label for label, index in label_to_id.items()}

    def paths_and_ids(subset: pd.DataFrame) -> tuple[list[str], np.ndarray]:
        paths = [str(resolve_project_path(value)) for value in subset["source_path"]]
        label_ids = np.asarray([label_to_id[label] for label in subset["raw_label"]], dtype=np.int32)
        return paths, label_ids

    metrics_stack: dict[str, list[float]] = {
        "accuracy": [],
        "balanced_accuracy": [],
        "f1_macro": [],
        "f1_weighted": [],
    }

    cv = StratifiedKFold(
        n_splits=folds_used,
        shuffle=True,
        random_state=random_state,
    )
    try:
        for fold_index, (train_idx, val_idx) in enumerate(
            cv.split(dataframe, dataframe["raw_label"]),
            start=1,
        ):
            fold_train = dataframe.iloc[train_idx]
            fold_val = dataframe.iloc[val_idx]

            train_paths, train_label_ids = paths_and_ids(fold_train)
            val_paths, val_label_ids = paths_and_ids(fold_val)

            train_dataset = _make_cnn_dataset(
                train_paths,
                train_label_ids,
                image_size,
                batch_size,
                shuffle=True,
                random_state=random_state + fold_index,
            )
            val_dataset = _make_cnn_dataset(
                val_paths,
                val_label_ids,
                image_size,
                batch_size,
                shuffle=False,
                random_state=random_state + fold_index,
            )

            model = _build_cnn_model(image_size=image_size, class_count=len(LABELS))
            early_stop = keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=5,
                restore_best_weights=True,
            )
            class_weight = _class_weight_dict(train_label_ids)
            model.fit(
                train_dataset,
                validation_data=val_dataset,
                epochs=epochs,
                callbacks=[early_stop],
                class_weight=class_weight,
                verbose=0,
            )

            predicted_probabilities = model.predict(val_dataset, verbose=0)
            predicted_ids = np.argmax(predicted_probabilities, axis=1)
            y_val = np.asarray([id_to_label[int(label_id)] for label_id in val_label_ids])
            predictions = np.asarray([id_to_label[int(label_id)] for label_id in predicted_ids])

            metrics_stack["accuracy"].append(float(accuracy_score(y_val, predictions)))
            metrics_stack["balanced_accuracy"].append(
                float(balanced_accuracy_score(y_val, predictions))
            )
            metrics_stack["f1_macro"].append(float(f1_score(y_val, predictions, average="macro")))
            metrics_stack["f1_weighted"].append(
                float(f1_score(y_val, predictions, average="weighted"))
            )
    except Exception as exc:
        summary["status"] = "failed"
        summary["reason"] = exc.__class__.__name__
        return summary

    summary["status"] = "completed"
    summary["metrics"] = {
        key: _summarize_cv_scores(np.asarray(values))
        for key, values in metrics_stack.items()
        if values
    }
    return summary


def _train_cnn_model(
    dataframe: pd.DataFrame,
    output_dir: Path,
    image_size: tuple[int, int],
    random_state: int,
    epochs: int,
    batch_size: int,
    cv_folds: int,
) -> dict[str, object]:
    from tensorflow import keras

    train_dataframe, test_dataframe = _split_manifest_dataframe(dataframe)
    decision_policy = _build_decision_policy(train_dataframe)
    cross_validation = _cross_validate_cnn(
        train_dataframe,
        image_size=image_size,
        batch_size=batch_size,
        random_state=random_state,
        epochs=epochs,
        cv_folds=cv_folds,
    )
    train_dataframe, validation_dataframe = train_test_split(
        train_dataframe,
        test_size=0.15,
        random_state=random_state,
        stratify=train_dataframe["raw_label"],
    )

    label_to_id = {label: index for index, label in enumerate(LABELS)}
    id_to_label = {index: label for label, index in label_to_id.items()}

    def paths_and_ids(subset: pd.DataFrame) -> tuple[list[str], np.ndarray]:
        paths = [str(resolve_project_path(value)) for value in subset["source_path"]]
        label_ids = np.asarray([label_to_id[label] for label in subset["raw_label"]], dtype=np.int32)
        return paths, label_ids

    train_paths, train_label_ids = paths_and_ids(train_dataframe)
    validation_paths, validation_label_ids = paths_and_ids(validation_dataframe)
    test_paths, test_label_ids = paths_and_ids(test_dataframe)

    train_dataset = _make_cnn_dataset(
        train_paths,
        train_label_ids,
        image_size,
        batch_size,
        shuffle=True,
        random_state=random_state,
    )
    validation_dataset = _make_cnn_dataset(
        validation_paths,
        validation_label_ids,
        image_size,
        batch_size,
        shuffle=False,
        random_state=random_state,
    )
    test_dataset = _make_cnn_dataset(
        test_paths,
        test_label_ids,
        image_size,
        batch_size,
        shuffle=False,
        random_state=random_state,
    )

    model = _build_cnn_model(image_size=image_size, class_count=len(LABELS))
    early_stop = keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=5,
        restore_best_weights=True,
    )
    class_weight = _class_weight_dict(train_label_ids)
    print(f"[train] fitting CNN with {len(train_paths)} training images")
    history = model.fit(
        train_dataset,
        validation_data=validation_dataset,
        epochs=epochs,
        callbacks=[early_stop],
        class_weight=class_weight,
        verbose=1,
    )

    print(f"[eval] evaluating CNN with {len(test_paths)} test images")
    loss, accuracy = model.evaluate(test_dataset, verbose=0)
    predicted_probabilities = model.predict(test_dataset, verbose=0)
    predicted_ids = np.argmax(predicted_probabilities, axis=1)
    y_test = np.asarray([id_to_label[int(label_id)] for label_id in test_label_ids])
    predictions = np.asarray([id_to_label[int(label_id)] for label_id in predicted_ids])

    report = classification_report(
        y_test,
        predictions,
        labels=list(LABELS),
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(y_test, predictions, labels=list(LABELS))

    metrics: dict[str, object] = {
        "generated_at": _utc_now(),
        "model_type": _model_description("cnn")[0],
        "model_kind": "cnn",
        "problem_type": "multiclass_radiography_classification",
        "labels": list(LABELS),
        "image_size": list(image_size),
        "color_mode": "rgb",
        "train_images": int(len(train_paths)),
        "validation_images": int(len(validation_paths)),
        "test_images": int(len(test_paths)),
        "skipped_images": 0,
        "epochs_requested": int(epochs),
        "epochs_trained": int(len(history.history.get("loss", []))),
        "loss": round(float(loss), 6),
        "accuracy": round(float(accuracy), 6),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_test, predictions)), 6),
        "f1_macro": round(float(f1_score(y_test, predictions, average="macro")), 6),
        "f1_weighted": round(float(f1_score(y_test, predictions, average="weighted")), 6),
        "cross_validation": cross_validation,
        "decision_policy": decision_policy,
        "history": {
            key: [round(float(value), 6) for value in values]
            for key, values in history.history.items()
        },
        "classification_report": report,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "radiography_classifier.h5"
    metrics_path = output_dir / "metrics.json"
    confusion_matrix_path = output_dir / "confusion_matrix.csv"
    model_card_path = output_dir / "model_card.md"

    temp_dir = output_dir / "_keras_tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    previous_temp_dir = tempfile.tempdir
    tempfile.tempdir = str(temp_dir)
    try:
        model.save(model_path)
    finally:
        tempfile.tempdir = previous_temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=True, indent=2), encoding="utf-8")
    pd.DataFrame(matrix, index=LABELS, columns=LABELS).to_csv(confusion_matrix_path)
    _write_model_card(model_card_path, metrics, image_size)

    metrics["artifacts"] = {
        "model": project_relative_ref(model_path),
        "metrics": project_relative_ref(metrics_path),
        "confusion_matrix": project_relative_ref(confusion_matrix_path),
        "model_card": project_relative_ref(model_card_path),
    }
    return metrics


def train_model(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    image_size: tuple[int, int] = (64, 64),
    random_state: int = 42,
    model_kind: str = "mlp",
    epochs: int = 30,
    batch_size: int = 32,
    cv_folds: int = 5,
) -> dict[str, object]:
    dataframe = _load_manifest(manifest_path)
    if model_kind == "cnn":
        return _train_cnn_model(
            dataframe=dataframe,
            output_dir=output_dir,
            image_size=image_size,
            random_state=random_state,
            epochs=epochs,
            batch_size=batch_size,
            cv_folds=cv_folds,
        )

    features, labels, splits, skipped = _extract_dataset(dataframe, image_size=image_size)

    train_mask = splits == "train"
    test_mask = splits == "test"
    if not train_mask.any() or not test_mask.any():
        raise ValueError("The manifest must contain both train and test splits.")

    x_train, y_train = features[train_mask], labels[train_mask]
    x_test, y_test = features[test_mask], labels[test_mask]
    train_dataframe = dataframe.iloc[np.where(train_mask)[0]]
    decision_policy = _build_decision_policy(train_dataframe)

    cross_validation = _cross_validate_sklearn(
        _build_model(random_state=random_state, model_kind=model_kind),
        x_train,
        y_train,
        cv_folds=cv_folds,
        random_state=random_state,
    )

    model = _build_model(random_state=random_state, model_kind=model_kind)
    print(f"[train] fitting model with {len(y_train)} training images")
    _fit_model(model, x_train, y_train, model_kind=model_kind)

    print(f"[eval] evaluating model with {len(y_test)} test images")
    predictions = model.predict(x_test)
    report = classification_report(
        y_test,
        predictions,
        labels=list(LABELS),
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(y_test, predictions, labels=list(LABELS))

    model_type, _ = _model_description(model_kind)
    metrics: dict[str, object] = {
        "generated_at": _utc_now(),
        "model_type": model_type,
        "model_kind": model_kind,
        "problem_type": "multiclass_radiography_classification",
        "labels": list(LABELS),
        "image_size": list(image_size),
        "train_images": int(len(y_train)),
        "test_images": int(len(y_test)),
        "skipped_images": int(len(skipped)),
        "accuracy": round(float(accuracy_score(y_test, predictions)), 6),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_test, predictions)), 6),
        "f1_macro": round(float(f1_score(y_test, predictions, average="macro")), 6),
        "f1_weighted": round(float(f1_score(y_test, predictions, average="weighted")), 6),
        "cross_validation": cross_validation,
        "decision_policy": decision_policy,
        "classification_report": report,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "radiography_classifier.pkl"
    metrics_path = output_dir / "metrics.json"
    confusion_matrix_path = output_dir / "confusion_matrix.csv"
    model_card_path = output_dir / "model_card.md"

    bundle = {
        "model": model,
        "labels": list(LABELS),
        "image_size": image_size,
        "trained_at": metrics["generated_at"],
        "metrics": metrics,
        "decision_policy": decision_policy,
    }
    with model_path.open("wb") as file:
        pickle.dump(bundle, file)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=True, indent=2), encoding="utf-8")
    pd.DataFrame(matrix, index=LABELS, columns=LABELS).to_csv(confusion_matrix_path)
    _write_model_card(model_card_path, metrics, image_size)

    if skipped:
        (output_dir / "skipped_images.txt").write_text("\n".join(skipped), encoding="utf-8")

    metrics["artifacts"] = {
        "model": project_relative_ref(model_path),
        "metrics": project_relative_ref(metrics_path),
        "confusion_matrix": project_relative_ref(confusion_matrix_path),
        "model_card": project_relative_ref(model_card_path),
    }
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the hospital radiography AI model")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--image-size", type=int, default=64)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--cv-folds", type=int, default=5)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument(
        "--model-kind",
        choices=("mlp", "cnn", "baseline"),
        default="mlp",
        help=(
            "Use mlp for a dense neural network, cnn for a Keras image CNN, "
            "or baseline for logistic SGD."
        ),
    )
    args = parser.parse_args()

    metrics = train_model(
        manifest_path=resolve_project_path(args.manifest),
        output_dir=resolve_project_path(args.output_dir),
        image_size=(args.image_size, args.image_size),
        random_state=args.random_state,
        model_kind=args.model_kind,
        epochs=args.epochs,
        batch_size=args.batch_size,
        cv_folds=args.cv_folds,
    )
    print(json.dumps(metrics, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

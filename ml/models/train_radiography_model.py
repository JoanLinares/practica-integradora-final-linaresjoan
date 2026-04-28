from __future__ import annotations

import argparse
import json
import pickle
import sys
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
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.models.radiography_classifier import LABELS, extract_image_features, resolve_project_path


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
    dataframe["source_path"] = dataframe["source_path"].map(lambda value: str(resolve_project_path(value)))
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


def _build_model(random_state: int) -> Pipeline:
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "classifier",
                SGDClassifier(
                    loss="log_loss",
                    penalty="l2",
                    alpha=0.0001,
                    max_iter=1200,
                    tol=0.001,
                    class_weight="balanced",
                    random_state=random_state,
                    n_jobs=1,
                ),
            ),
        ]
    )


def _write_model_card(
    path: Path,
    metrics: dict[str, object],
    image_size: tuple[int, int],
) -> None:
    content = f"""# Modelo de IA: clasificador de radiografias

## Problema resuelto

Clasificacion multiclase de radiografias de torax en `NORMAL`, `PNEUMONIA` y `COVID19`.

## Modelo seleccionado

Se utiliza un clasificador lineal `SGDClassifier` con perdida logistica sobre caracteristicas
extraidas de cada imagen: pixeles normalizados en escala de grises, histograma de intensidad y
estadisticos de textura basados en gradientes.

## Justificacion

Este enfoque es adecuado como baseline academico porque es reproducible, ligero, entrenable en CPU
y permite validar de extremo a extremo el flujo de IA sin depender de GPU. Ademas, usa clases
balanceadas para reducir el impacto del desbalance entre pacientes sanos, neumonia y COVID-19.

## Preparacion de entrada

- Tamano de imagen para el modelo: `{image_size[0]}x{image_size[1]}`.
- Color: escala de grises.
- Escalado de pixeles: rango `0..1`.
- Particion: entrenamiento con `train` y evaluacion con `test`.

## Resultados

- Accuracy: `{metrics["accuracy"]}`.
- Balanced accuracy: `{metrics["balanced_accuracy"]}`.
- F1 macro: `{metrics["f1_macro"]}`.
- F1 weighted: `{metrics["f1_weighted"]}`.

## Limitaciones

El modelo no sustituye una validacion clinica. Para produccion sanitaria seria recomendable
compararlo con una CNN o transfer learning, revisar sesgos del dataset y realizar validacion
externa con datos hospitalarios reales.
"""
    path.write_text(content, encoding="utf-8")


def train_model(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    image_size: tuple[int, int] = (64, 64),
    random_state: int = 42,
) -> dict[str, object]:
    dataframe = _load_manifest(manifest_path)
    features, labels, splits, skipped = _extract_dataset(dataframe, image_size=image_size)

    train_mask = splits == "train"
    test_mask = splits == "test"
    if not train_mask.any() or not test_mask.any():
        raise ValueError("The manifest must contain both train and test splits.")

    x_train, y_train = features[train_mask], labels[train_mask]
    x_test, y_test = features[test_mask], labels[test_mask]

    model = _build_model(random_state=random_state)
    print(f"[train] fitting model with {len(y_train)} training images")
    model.fit(x_train, y_train)

    print(f"[eval] evaluating model with {len(y_test)} test images")
    predictions = model.predict(x_test)
    report = classification_report(y_test, predictions, labels=list(LABELS), output_dict=True)
    matrix = confusion_matrix(y_test, predictions, labels=list(LABELS))

    metrics: dict[str, object] = {
        "generated_at": _utc_now(),
        "model_type": "SGDClassifier logistic baseline",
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
    }
    with model_path.open("wb") as file:
        pickle.dump(bundle, file)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=True, indent=2), encoding="utf-8")
    pd.DataFrame(matrix, index=LABELS, columns=LABELS).to_csv(confusion_matrix_path)
    _write_model_card(model_card_path, metrics, image_size)

    if skipped:
        (output_dir / "skipped_images.txt").write_text("\n".join(skipped), encoding="utf-8")

    metrics["artifacts"] = {
        "model": str(model_path),
        "metrics": str(metrics_path),
        "confusion_matrix": str(confusion_matrix_path),
        "model_card": str(model_card_path),
    }
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the hospital radiography AI model")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--image-size", type=int, default=64)
    parser.add_argument("--random-state", type=int, default=42)
    args = parser.parse_args()

    metrics = train_model(
        manifest_path=resolve_project_path(args.manifest),
        output_dir=resolve_project_path(args.output_dir),
        image_size=(args.image_size, args.image_size),
        random_state=args.random_state,
    )
    print(json.dumps(metrics, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

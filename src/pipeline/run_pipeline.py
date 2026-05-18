from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.pipeline.config import PROJECT_ROOT, get_settings
from src.pipeline.database import (
    log_event,
    save_output_to_mongo,
    write_dataframe_to_neon,
    write_json_summary_to_neon,
    write_radiography_warehouse_to_neon,
)
from src.pipeline.image_dataset import (
    build_manifest,
    clean_manifest,
    quality_report,
    save_json_report,
    summarize_manifest,
    transform_manifest,
)
from src.pipeline.spark_jobs import create_spark_summary


def _save_csv(dataframe: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(path, index=False)


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Required pipeline artifact not found: {path}")
    return pd.read_csv(path)


def _project_ref(path: Path) -> str:
    try:
        return path.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return path.name if path.is_absolute() else path.as_posix()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_float(value: object) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return -1.0


def _cv_metric_mean(cv_metrics: object, key: str) -> object:
    if not isinstance(cv_metrics, dict):
        return None
    metric = cv_metrics.get(key)
    if not isinstance(metric, dict):
        return None
    return metric.get("mean")


def _selection_score(metrics: dict[str, object]) -> tuple[float, float, str]:
    cross_validation = metrics.get("cross_validation")
    if isinstance(cross_validation, dict) and cross_validation.get("status") == "completed":
        cv_metrics = cross_validation.get("metrics", {})
        f1_macro = _safe_float(_cv_metric_mean(cv_metrics, "f1_macro"))
        accuracy = _safe_float(_cv_metric_mean(cv_metrics, "accuracy"))
        return f1_macro, accuracy, "cross_validation"
    return _safe_float(metrics.get("f1_macro")), _safe_float(metrics.get("accuracy")), "test"


def _select_best_model(model_results: dict[str, dict[str, object]]) -> dict[str, object]:
    best_kind = None
    best_score = (-1.0, -1.0)
    best_source = "test"
    candidates: dict[str, object] = {}
    raw_scores: dict[str, tuple[float, float, str]] = {}

    for model_kind, metrics in model_results.items():
        if not isinstance(metrics, dict):
            continue
        f1_score_value, accuracy_value, source = _selection_score(metrics)
        raw_scores[model_kind] = (f1_score_value, accuracy_value, source)
        candidates[model_kind] = {
            "selection_score": f1_score_value,
            "selection_tiebreaker": accuracy_value,
            "selection_source": source,
            "artifacts": metrics.get("artifacts", {}),
        }
        if f1_score_value > best_score[0] or (
            f1_score_value == best_score[0] and accuracy_value > best_score[1]
        ):
            best_kind = model_kind
            best_score = (f1_score_value, accuracy_value)
            best_source = source

    if "cnn" in raw_scores and best_kind != "cnn":
        cnn_f1, cnn_accuracy, cnn_source = raw_scores["cnn"]
        if best_score[0] - cnn_f1 <= 0.02:
            best_kind = "cnn"
            best_score = (cnn_f1, cnn_accuracy)
            best_source = cnn_source

    if best_kind is None:
        return {
            "status": "no_candidates",
            "selection_metric": "f1_macro",
            "selection_tiebreaker": "accuracy",
            "candidates": candidates,
        }

    best_metrics = model_results.get(best_kind, {})
    best_artifacts = best_metrics.get("artifacts", {}) if isinstance(best_metrics, dict) else {}

    selection = {
        "status": "selected",
        "selected_model_kind": best_kind,
        "selection_metric": "f1_macro",
        "selection_metric_source": best_source,
        "selection_score": best_score[0],
        "selection_tiebreaker": "accuracy",
        "selection_tiebreaker_score": best_score[1],
        "model_path": best_artifacts.get("model"),
        "metrics_path": best_artifacts.get("metrics"),
        "generated_at": _utc_now(),
        "candidates": candidates,
    }

    best_model_path = PROJECT_ROOT / "ml" / "model_artifacts" / "best_model.json"
    best_model_path.parent.mkdir(parents=True, exist_ok=True)
    best_model_path.write_text(
        json.dumps(selection, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )
    return selection


def run_ingestion() -> pd.DataFrame:
    settings = get_settings()
    log_event(settings, "ingestion", "info", "Building image manifest")
    manifest = build_manifest(
        settings.dataset_root,
        storage_provider=settings.image_storage_provider,
        storage_prefix=settings.image_storage_prefix,
    )
    _save_csv(manifest, settings.raw_manifest_path)
    write_dataframe_to_neon(settings, manifest, "radiography_manifest_raw")
    save_output_to_mongo(
        settings,
        "radiography_ingestion",
        {
            "records": int(len(manifest)),
            "artifact": _project_ref(settings.raw_manifest_path),
            "dataset_root": _project_ref(settings.dataset_root),
        },
    )
    log_event(
        settings,
        "ingestion",
        "info",
        "Manifest generated",
        {"records": int(len(manifest)), "artifact": _project_ref(settings.raw_manifest_path)},
    )
    return manifest


def run_cleaning(manifest: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    settings = get_settings()
    log_event(settings, "cleaning", "info", "Validating image metadata and duplicates")
    source = manifest if manifest is not None else _read_csv(settings.raw_manifest_path)
    clean, rejected = clean_manifest(source)
    _save_csv(clean, settings.clean_manifest_path)
    _save_csv(rejected, settings.rejected_manifest_path)
    report = quality_report(clean, rejected)
    save_json_report(settings.processed_dir / "quality_report.json", report)
    write_dataframe_to_neon(settings, clean, "radiography_manifest_clean")
    write_dataframe_to_neon(settings, rejected, "radiography_quality_issues")
    save_output_to_mongo(settings, "radiography_quality_report", report)
    log_event(
        settings,
        "cleaning",
        "info",
        "Quality validation completed",
        report,
    )
    return clean, rejected


def run_transformation(
    clean: pd.DataFrame | None = None,
    write_images: bool = False,
) -> pd.DataFrame:
    settings = get_settings()
    log_event(settings, "transformation", "info", "Preparing model-ready metadata")
    source = clean if clean is not None else _read_csv(settings.clean_manifest_path)
    transformed = transform_manifest(
        source,
        target_size=settings.target_image_size,
        transformed_images_dir=settings.transformed_images_dir,
        write_images=write_images,
    )
    _save_csv(transformed, settings.transformed_manifest_path)
    write_dataframe_to_neon(settings, transformed, "radiography_manifest_transformed")
    write_radiography_warehouse_to_neon(settings, transformed)
    save_output_to_mongo(
        settings,
        "radiography_transformation",
        {
            "records": int(len(transformed)),
            "artifact": _project_ref(settings.transformed_manifest_path),
            "target_image_size": list(settings.target_image_size),
            "images_written": write_images,
        },
    )
    log_event(
        settings,
        "transformation",
        "info",
        "Transformation metadata generated",
        {"records": int(len(transformed)), "write_images": write_images},
    )
    return transformed


def run_analysis(transformed: pd.DataFrame | None = None, use_spark: bool = False) -> dict[str, object]:
    settings = get_settings()
    log_event(settings, "analysis", "info", "Generating dataset analysis")
    source = transformed if transformed is not None else _read_csv(settings.transformed_manifest_path)
    summary = summarize_manifest(source)
    save_json_report(settings.analysis_report_path, summary)
    write_json_summary_to_neon(settings, summary)
    save_output_to_mongo(settings, "radiography_analysis_report", summary)

    if use_spark:
        try:
            spark_summary = create_spark_summary(
                settings.transformed_manifest_path,
                settings.spark_output_dir,
            )
            summary["spark_summary"] = spark_summary
            save_json_report(settings.analysis_report_path, summary)
            save_output_to_mongo(settings, "radiography_spark_summary", {"rows": spark_summary})
        except Exception as exc:
            log_event(
                settings,
                "analysis",
                "warning",
                "PySpark summary could not be generated",
                {"error": exc.__class__.__name__},
            )

    log_event(
        settings,
        "analysis",
        "info",
        "Analysis report generated",
        {"artifact": _project_ref(settings.analysis_report_path)},
    )
    return summary


def run_model_training(
    model_kind: str,
    image_size: tuple[int, int] | None = None,
    epochs: int = 30,
    batch_size: int = 32,
    random_state: int = 42,
    cv_folds: int = 5,
) -> dict[str, object]:
    settings = get_settings()
    from ml.models.train_radiography_model import train_model

    if model_kind == "mlp":
        output_dir = PROJECT_ROOT / "ml" / "model_artifacts" / "radiography_classifier_mlp"
        resolved_image_size = image_size or (32, 32)
    elif model_kind == "cnn":
        output_dir = PROJECT_ROOT / "ml" / "model_artifacts" / "radiography_classifier_cnn"
        resolved_image_size = image_size or (128, 128)
    else:
        raise ValueError(f"Unsupported pipeline model training kind: {model_kind}")

    log_event(
        settings,
        f"training_{model_kind}",
        "info",
        f"Training radiography {model_kind.upper()} model",
        {
            "manifest": _project_ref(settings.clean_manifest_path),
            "output_dir": _project_ref(output_dir),
            "image_size": list(resolved_image_size),
            "epochs": epochs,
            "batch_size": batch_size,
            "cv_folds": cv_folds,
        },
    )
    metrics = train_model(
        manifest_path=settings.clean_manifest_path,
        output_dir=output_dir,
        image_size=resolved_image_size,
        model_kind=model_kind,
        random_state=random_state,
        epochs=epochs,
        batch_size=batch_size,
        cv_folds=cv_folds,
    )
    save_output_to_mongo(settings, f"radiography_model_{model_kind}_metrics", metrics)
    log_event(
        settings,
        f"training_{model_kind}",
        "info",
        f"Radiography {model_kind.upper()} model training completed",
        {
            "accuracy": metrics.get("accuracy"),
            "balanced_accuracy": metrics.get("balanced_accuracy"),
            "f1_macro": metrics.get("f1_macro"),
            "artifacts": metrics.get("artifacts", {}),
        },
    )
    return metrics


def run_all(write_images: bool = False, use_spark: bool = False) -> dict[str, object]:
    manifest = run_ingestion()
    clean, _rejected = run_cleaning(manifest)
    transformed = run_transformation(clean, write_images=write_images)
    return run_analysis(transformed, use_spark=use_spark)


def main() -> None:
    parser = argparse.ArgumentParser(description="Hospital radiography data pipeline")
    parser.add_argument("--all", action="store_true", help="Run ingestion, cleaning, transformation and analysis")
    parser.add_argument("--ingest", action="store_true", help="Run ingestion only")
    parser.add_argument("--clean", action="store_true", help="Run cleaning only")
    parser.add_argument("--transform", action="store_true", help="Run transformation only")
    parser.add_argument("--analyze", action="store_true", help="Run analysis only")
    parser.add_argument("--train-models", action="store_true", help="Train both MLP and CNN models")
    parser.add_argument("--train-mlp", action="store_true", help="Train the MLP radiography model")
    parser.add_argument("--train-cnn", action="store_true", help="Train the CNN radiography model")
    parser.add_argument("--write-images", action="store_true", help="Write resized grayscale images to processed storage")
    parser.add_argument("--spark", action="store_true", help="Generate an additional PySpark summary")
    parser.add_argument("--mlp-image-size", type=int, default=32, help="Square image size for MLP training")
    parser.add_argument("--cnn-image-size", type=int, default=128, help="Square image size for CNN training")
    parser.add_argument("--cv-folds", type=int, default=5, help="Number of folds for cross-validation")
    parser.add_argument("--epochs", type=int, default=30, help="Maximum epochs for CNN training")
    parser.add_argument("--batch-size", type=int, default=32, help="Batch size for CNN training")
    parser.add_argument("--random-state", type=int, default=42, help="Random seed for model training")
    args = parser.parse_args()

    train_requested = args.train_models or args.train_mlp or args.train_cnn
    data_requested = args.ingest or args.clean or args.transform or args.analyze

    if args.all or not any([data_requested, train_requested]):
        summary = run_all(write_images=args.write_images, use_spark=args.spark)
    else:
        summary = {}
        manifest = run_ingestion() if args.ingest else None
        clean = None
        if args.clean:
            clean, _ = run_cleaning(manifest)
        if args.transform:
            transformed = run_transformation(clean, write_images=args.write_images)
        else:
            transformed = None
        if args.analyze:
            summary = run_analysis(transformed, use_spark=args.spark)

    if train_requested:
        summary = dict(summary) if isinstance(summary, dict) else {"pipeline": summary}
        model_results: dict[str, object] = {}
        if args.train_models or args.train_mlp:
            model_results["mlp"] = run_model_training(
                "mlp",
                image_size=(args.mlp_image_size, args.mlp_image_size),
                epochs=args.epochs,
                batch_size=args.batch_size,
                random_state=args.random_state,
                cv_folds=args.cv_folds,
            )
        if args.train_models or args.train_cnn:
            model_results["cnn"] = run_model_training(
                "cnn",
                image_size=(args.cnn_image_size, args.cnn_image_size),
                epochs=args.epochs,
                batch_size=args.batch_size,
                random_state=args.random_state,
                cv_folds=args.cv_folds,
            )
        summary["models"] = model_results
        if model_results:
            selection = _select_best_model(model_results)
            summary["model_selection"] = selection
            save_output_to_mongo(get_settings(), "radiography_model_selection", selection)

    print(json.dumps(summary, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

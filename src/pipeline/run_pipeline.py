from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from src.pipeline.config import get_settings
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
            "artifact": str(settings.raw_manifest_path),
            "dataset_root": str(settings.dataset_root),
        },
    )
    log_event(
        settings,
        "ingestion",
        "info",
        "Manifest generated",
        {"records": int(len(manifest)), "artifact": str(settings.raw_manifest_path)},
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
            "artifact": str(settings.transformed_manifest_path),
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
        {"artifact": str(settings.analysis_report_path)},
    )
    return summary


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
    parser.add_argument("--write-images", action="store_true", help="Write resized grayscale images to processed storage")
    parser.add_argument("--spark", action="store_true", help="Generate an additional PySpark summary")
    args = parser.parse_args()

    if args.all or not any([args.ingest, args.clean, args.transform, args.analyze]):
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

    print(json.dumps(summary, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_ROOT = PROJECT_ROOT / "ml" / "data" / "Dataset"
DEFAULT_PROCESSED_DIR = PROJECT_ROOT / "ml" / "data" / "processed"


def _resolve_path(value: str | None, default: Path) -> Path:
    if not value:
        return default

    path = Path(value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


@dataclass(frozen=True)
class PipelineSettings:
    dataset_root: Path
    processed_dir: Path
    raw_manifest_path: Path
    clean_manifest_path: Path
    transformed_manifest_path: Path
    rejected_manifest_path: Path
    analysis_report_path: Path
    spark_output_dir: Path
    transformed_images_dir: Path
    target_image_size: tuple[int, int]
    neon_database_url: str | None
    mongo_uri: str | None
    mongo_db: str
    mongo_logs_collection: str
    mongo_outputs_collection: str
    mongo_timeout_ms: int
    image_storage_provider: str
    image_storage_prefix: str


def get_settings() -> PipelineSettings:
    load_dotenv()

    dataset_root = _resolve_path(os.getenv("PIPELINE_DATASET_ROOT"), DEFAULT_DATASET_ROOT)
    processed_dir = _resolve_path(os.getenv("PIPELINE_PROCESSED_DIR"), DEFAULT_PROCESSED_DIR)
    target_width = int(os.getenv("PIPELINE_TARGET_WIDTH", "224"))
    target_height = int(os.getenv("PIPELINE_TARGET_HEIGHT", "224"))

    return PipelineSettings(
        dataset_root=dataset_root,
        processed_dir=processed_dir,
        raw_manifest_path=processed_dir / "manifest_raw.csv",
        clean_manifest_path=processed_dir / "manifest_clean.csv",
        transformed_manifest_path=processed_dir / "manifest_transformed.csv",
        rejected_manifest_path=processed_dir / "manifest_rejected.csv",
        analysis_report_path=processed_dir / "analysis_report.json",
        spark_output_dir=processed_dir / "spark_summary",
        transformed_images_dir=processed_dir / "images_224",
        target_image_size=(target_width, target_height),
        neon_database_url=os.getenv("NEON_DATABASE_URL") or os.getenv("DATABASE_URL"),
        mongo_uri=os.getenv("MONGO_URI") or os.getenv("MONGODB_URI"),
        mongo_db=os.getenv("MONGO_DB", "hospital_support"),
        mongo_logs_collection=os.getenv("MONGO_LOGS_COLLECTION", "logs"),
        mongo_outputs_collection=os.getenv("MONGO_OUTPUTS_COLLECTION", "outputs"),
        mongo_timeout_ms=int(os.getenv("MONGO_TIMEOUT_MS", "5000")),
        image_storage_provider=os.getenv("PIPELINE_IMAGE_STORAGE_PROVIDER", "dataset"),
        image_storage_prefix=os.getenv("PIPELINE_IMAGE_STORAGE_PREFIX", ""),
    )

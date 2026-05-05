from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import pandas as pd
from PIL import Image, UnidentifiedImageError


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
PROJECT_ROOT = Path(__file__).resolve().parents[2]
LABELS = ("NORMAL", "PNEUMONIA", "COVID19")
LABEL_TO_CLINICAL_NAME = {
    "NORMAL": "Sana",
    "PNEUMONIA": "Neumonia",
    "COVID19": "COVID-19",
}
LABEL_TO_CLASS_ID = {
    "NORMAL": 0,
    "PNEUMONIA": 1,
    "COVID19": 2,
}


@dataclass(frozen=True)
class ImageMetadata:
    width: int | None
    height: int | None
    mode: str | None
    image_format: str | None
    is_valid: bool
    issues: list[str]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _portable_path(path: Path) -> str:
    resolved_path = path.resolve()
    try:
        return resolved_path.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(resolved_path)


def _resolve_local_path(path_value: str | Path) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


def _storage_key(relative_path: str, storage_prefix: str = "") -> str:
    normalized_prefix = storage_prefix.strip().strip("/").replace("\\", "/")
    normalized_path = relative_path.strip().lstrip("/").replace("\\", "/")
    if not normalized_prefix:
        return normalized_path
    return f"{normalized_prefix}/{normalized_path}"


def _inspect_image(path: Path) -> ImageMetadata:
    issues: list[str] = []
    try:
        with Image.open(path) as image:
            width, height = image.size
            mode = image.mode
            image_format = image.format
            image.verify()

        if width <= 0 or height <= 0:
            issues.append("invalid_dimensions")

        return ImageMetadata(
            width=width,
            height=height,
            mode=mode,
            image_format=image_format,
            is_valid=len(issues) == 0,
            issues=issues,
        )
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return ImageMetadata(
            width=None,
            height=None,
            mode=None,
            image_format=None,
            is_valid=False,
            issues=[f"corrupt_or_unreadable:{exc.__class__.__name__}"],
        )


def _iter_image_files(dataset_root: Path) -> Iterable[tuple[str, str, Path]]:
    for split_dir in sorted(dataset_root.iterdir()):
        if not split_dir.is_dir():
            continue

        for label_dir in sorted(split_dir.iterdir()):
            if not label_dir.is_dir():
                continue

            for image_path in sorted(label_dir.rglob("*")):
                if image_path.is_file() and image_path.suffix.lower() in IMAGE_EXTENSIONS:
                    yield split_dir.name.lower(), label_dir.name.upper(), image_path


def build_manifest(
    dataset_root: Path,
    include_hash: bool = True,
    storage_provider: str = "dataset",
    storage_prefix: str = "",
) -> pd.DataFrame:
    dataset_root = dataset_root.resolve()
    if not dataset_root.exists():
        raise FileNotFoundError(f"Dataset root not found: {dataset_root}")

    rows: list[dict[str, object]] = []
    ingested_at = _utc_now()

    for split, raw_label, image_path in _iter_image_files(dataset_root):
        stat = image_path.stat()
        metadata = _inspect_image(image_path)
        sha256 = _sha256_file(image_path) if include_hash else ""
        image_id = sha256[:16] if sha256 else f"{split}-{raw_label}-{image_path.stem}"
        relative_path = image_path.relative_to(dataset_root).as_posix()

        rows.append(
            {
                "image_id": image_id,
                "source_path": _portable_path(image_path),
                "relative_path": relative_path,
                "storage_provider": storage_provider,
                "storage_key": _storage_key(relative_path, storage_prefix),
                "split": split,
                "raw_label": raw_label,
                "clinical_label": LABEL_TO_CLINICAL_NAME.get(raw_label, raw_label.title()),
                "file_name": image_path.name,
                "extension": image_path.suffix.lower(),
                "file_size_bytes": stat.st_size,
                "modified_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                "sha256": sha256,
                "width": metadata.width,
                "height": metadata.height,
                "image_mode": metadata.mode,
                "image_format": metadata.image_format,
                "is_valid_image": metadata.is_valid,
                "quality_issues": ";".join(metadata.issues),
                "ingested_at": ingested_at,
            }
        )

    return pd.DataFrame(rows)


def clean_manifest(manifest: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    dataframe = manifest.copy()
    required_columns = ["source_path", "split", "raw_label", "file_size_bytes", "sha256"]

    incomplete = pd.Series(False, index=dataframe.index)
    for column in required_columns:
        if column not in dataframe.columns:
            dataframe[column] = ""
        incomplete = incomplete | dataframe[column].isna() | (dataframe[column].astype(str) == "")

    invalid_label = ~dataframe["raw_label"].isin(LABELS)
    invalid_image = dataframe["is_valid_image"].astype(str).str.lower() != "true"
    empty_file = pd.to_numeric(dataframe["file_size_bytes"], errors="coerce").fillna(0) <= 0
    duplicated = dataframe.duplicated(subset=["sha256"], keep="first") & (
        dataframe["sha256"].astype(str) != ""
    )

    dataframe["is_duplicate"] = duplicated
    dataframe["is_incomplete"] = incomplete
    dataframe["quality_status"] = "passed"

    issue_map = {
        "incomplete_metadata": incomplete,
        "unknown_label": invalid_label,
        "invalid_image": invalid_image,
        "empty_file": empty_file,
        "duplicate_image": duplicated,
    }

    normalized_issues: list[str] = []
    for index in dataframe.index:
        issues = [
            issue_name
            for issue_name, mask in issue_map.items()
            if bool(mask.loc[index])
        ]
        previous_issues = str(dataframe.loc[index, "quality_issues"] or "").strip()
        if previous_issues and previous_issues.lower() != "nan":
            issues.append(previous_issues)
        normalized_issues.append(";".join(issues))

    dataframe["quality_issues_normalized"] = normalized_issues
    rejected_mask = incomplete | invalid_label | invalid_image | empty_file | duplicated
    dataframe.loc[rejected_mask, "quality_status"] = "rejected"

    clean = dataframe.loc[~rejected_mask].reset_index(drop=True)
    rejected = dataframe.loc[rejected_mask].reset_index(drop=True)
    return clean, rejected


def transform_manifest(
    clean_manifest_dataframe: pd.DataFrame,
    target_size: tuple[int, int] = (224, 224),
    transformed_images_dir: Path | None = None,
    write_images: bool = False,
) -> pd.DataFrame:
    dataframe = clean_manifest_dataframe.copy()
    width, height = target_size

    if "storage_provider" not in dataframe.columns:
        dataframe["storage_provider"] = "dataset"
    if "storage_key" not in dataframe.columns:
        dataframe["storage_key"] = dataframe["relative_path"].map(lambda value: _storage_key(str(value)))

    dataframe["class_id"] = dataframe["raw_label"].map(LABEL_TO_CLASS_ID)
    dataframe["target_width"] = width
    dataframe["target_height"] = height
    dataframe["pixel_scaling"] = "0_1"
    dataframe["color_mode"] = "grayscale"
    dataframe["model_input_shape"] = f"{height}x{width}x1"
    dataframe["transformed_storage_key"] = dataframe.apply(
        lambda row: _transformed_storage_key(row, target_size),
        axis=1,
    )

    if write_images:
        if transformed_images_dir is None:
            raise ValueError("transformed_images_dir is required when write_images=True")
        dataframe["transformed_path"] = dataframe.apply(
            lambda row: _write_transformed_image(row, transformed_images_dir, target_size),
            axis=1,
        )
    else:
        dataframe["transformed_path"] = ""

    return dataframe


def _transformed_storage_key(row: pd.Series, target_size: tuple[int, int]) -> str:
    width, height = target_size
    relative_path = Path(str(row["relative_path"]).replace("\\", "/"))
    transformed_path = relative_path.with_suffix(".png").as_posix()
    return f"processed/images_{width}x{height}/{transformed_path}"


def _write_transformed_image(row: pd.Series, output_root: Path, target_size: tuple[int, int]) -> str:
    source_path = _resolve_local_path(str(row["source_path"]))
    split = str(row["split"])
    label = str(row["raw_label"])
    output_dir = output_root / split / label
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{source_path.stem}.png"

    with Image.open(source_path) as image:
        transformed = image.convert("L").resize(target_size)
        transformed.save(output_path)

    return _portable_path(output_path)


def summarize_manifest(dataframe: pd.DataFrame) -> dict[str, object]:
    if dataframe.empty:
        return {
            "generated_at": _utc_now(),
            "total_images": 0,
            "message": "No images available for analysis",
        }

    size_mb = pd.to_numeric(dataframe["file_size_bytes"], errors="coerce").fillna(0) / 1024 / 1024
    width = pd.to_numeric(dataframe["width"], errors="coerce")
    height = pd.to_numeric(dataframe["height"], errors="coerce")

    by_split_label = (
        dataframe.groupby(["split", "raw_label"])
        .size()
        .reset_index(name="count")
        .sort_values(["split", "raw_label"])
        .to_dict(orient="records")
    )

    return {
        "generated_at": _utc_now(),
        "total_images": int(len(dataframe)),
        "class_distribution": dataframe["raw_label"].value_counts().sort_index().to_dict(),
        "split_distribution": dataframe["split"].value_counts().sort_index().to_dict(),
        "by_split_and_label": by_split_label,
        "storage": {
            "total_size_mb": round(float(size_mb.sum()), 2),
            "average_size_mb": round(float(size_mb.mean()), 4),
        },
        "dimensions": {
            "min_width": int(width.min()),
            "max_width": int(width.max()),
            "median_width": float(width.median()),
            "min_height": int(height.min()),
            "max_height": int(height.max()),
            "median_height": float(height.median()),
        },
    }


def quality_report(clean: pd.DataFrame, rejected: pd.DataFrame) -> dict[str, object]:
    rejected_reasons: dict[str, int] = {}
    if not rejected.empty:
        for value in rejected["quality_issues_normalized"].fillna("unknown"):
            for issue in str(value).split(";"):
                if issue:
                    rejected_reasons[issue] = rejected_reasons.get(issue, 0) + 1

    return {
        "generated_at": _utc_now(),
        "accepted_records": int(len(clean)),
        "rejected_records": int(len(rejected)),
        "rejection_reasons": rejected_reasons,
    }


def save_json_report(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")

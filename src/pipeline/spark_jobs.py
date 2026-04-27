from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path


def _patch_tempfile_mkdtemp(workspace_tmp_dir: Path) -> None:
    def workspace_mkdtemp(
        suffix: str | None = None,
        prefix: str | None = None,
        dir: str | None = None,
    ) -> str:
        base_dir = Path(dir) if dir else workspace_tmp_dir
        base_dir.mkdir(parents=True, exist_ok=True)
        safe_prefix = prefix or "tmp"
        safe_suffix = suffix or ""

        for _ in range(100):
            candidate = base_dir / f"{safe_prefix}{uuid.uuid4().hex}{safe_suffix}"
            try:
                candidate.mkdir(parents=True, exist_ok=False)
                return str(candidate)
            except FileExistsError:
                continue

        raise FileExistsError(f"Could not create temporary directory in {base_dir}")

    tempfile.mkdtemp = workspace_mkdtemp
    tempfile.tempdir = str(workspace_tmp_dir)


def create_spark_summary(manifest_csv: Path, output_dir: Path) -> list[dict[str, object]]:
    from pyspark.sql import SparkSession

    spark_tmp_dir = output_dir.parent / "_spark_tmp"
    spark_tmp_dir.mkdir(parents=True, exist_ok=True)
    _patch_tempfile_mkdtemp(spark_tmp_dir)
    os.environ["TMP"] = str(spark_tmp_dir)
    os.environ["TEMP"] = str(spark_tmp_dir)
    os.environ["TMPDIR"] = str(spark_tmp_dir)
    os.environ["SPARK_LOCAL_DIRS"] = str(spark_tmp_dir)

    spark = (
        SparkSession.builder.appName("hospital-radiography-pipeline")
        .master("local[*]")
        .config("spark.local.dir", str(spark_tmp_dir))
        .config("spark.driver.extraJavaOptions", f"-Djava.io.tmpdir={spark_tmp_dir}")
        .getOrCreate()
    )

    try:
        dataframe = (
            spark.read.option("header", "true")
            .option("inferSchema", "true")
            .csv(str(manifest_csv))
        )
        summary = dataframe.groupBy("split", "raw_label").count().orderBy("split", "raw_label")
        output_dir.mkdir(parents=True, exist_ok=True)
        summary.write.mode("overwrite").json(str(output_dir))
        return [row.asDict() for row in summary.collect()]
    finally:
        spark.stop()

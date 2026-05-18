from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator


PROJECT_DIR = "/opt/airflow/project"

COMMON_ENV = {
    "PYTHONPATH": PROJECT_DIR,
    "PIPELINE_DATASET_ROOT": f"{PROJECT_DIR}/ml/data/Dataset",
    "PIPELINE_PROCESSED_DIR": f"{PROJECT_DIR}/ml/data/processed",
}


default_args = {
    "owner": "hospital-data-team",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=10),
}


with DAG(
    dag_id="hospital_radiography_pipeline_daily",
    description="Ejecuta diariamente la pipeline y reentrena los modelos MLP/CNN.",
    default_args=default_args,
    schedule="0 2 * * *",
    start_date=pendulum.datetime(2026, 5, 11, tz="Europe/Madrid"),
    catchup=False,
    max_active_runs=1,
    tags=["hospital", "radiography", "pipeline"],
) as dag:
    dag.doc_md = """
    # Hospital Radiography Pipeline

    Orquesta la pipeline de datos en fases independientes:
    ingesta, limpieza, transformacion, analisis y entrenamiento de
    modelos MLP y CNN. La planificacion esta fijada a las 02:00 cada dia en
    la zona horaria Europe/Madrid.
    """

    ingest_manifest = BashOperator(
        task_id="ingest_manifest",
        bash_command=f"cd {PROJECT_DIR} && python -m src.pipeline.run_pipeline --ingest",
        append_env=True,
        env=COMMON_ENV,
    )

    clean_quality = BashOperator(
        task_id="clean_quality",
        bash_command=f"cd {PROJECT_DIR} && python -m src.pipeline.run_pipeline --clean",
        append_env=True,
        env=COMMON_ENV,
    )

    transform_metadata = BashOperator(
        task_id="transform_metadata",
        bash_command=f"cd {PROJECT_DIR} && python -m src.pipeline.run_pipeline --transform",
        append_env=True,
        env=COMMON_ENV,
    )

    analyze_dataset = BashOperator(
        task_id="analyze_dataset",
        bash_command=f"cd {PROJECT_DIR} && python -m src.pipeline.run_pipeline --analyze",
        append_env=True,
        env=COMMON_ENV,
    )

    train_radiography_mlp = BashOperator(
        task_id="train_radiography_mlp",
        bash_command=(
            f"cd {PROJECT_DIR} && "
            "python -m src.pipeline.run_pipeline "
            "--train-mlp "
            "--mlp-image-size 32"
        ),
        append_env=True,
        env=COMMON_ENV,
    )

    train_radiography_cnn = BashOperator(
        task_id="train_radiography_cnn",
        bash_command=(
            f"cd {PROJECT_DIR} && "
            "python -m src.pipeline.run_pipeline "
            "--train-cnn "
            "--cnn-image-size 128 "
            "--epochs 30 "
            "--batch-size 32"
        ),
        append_env=True,
        env=COMMON_ENV,
    )

    (
        ingest_manifest
        >> clean_quality
        >> transform_metadata
        >> analyze_dataset
    )

    analyze_dataset >> [train_radiography_mlp, train_radiography_cnn]

# Sistema Inteligente de Soporte Hospitalario

Proyecto para clasificar radiografias de torax en tres clases: `NORMAL`, `PNEUMONIA` y `COVID19`.

## Pipeline de datos

El dataset esperado esta en:

```text
ml/data/Dataset/train/<clase>/*.jpg
ml/data/Dataset/test/<clase>/*.jpg
```

Ejecucion local desde PowerShell:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline.run_pipeline --all
```

Con resumen adicional en PySpark:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline.run_pipeline --all --spark
```

Para ejecutar `--spark` en local hace falta tener Java instalado y `JAVA_HOME` configurado. El `Dockerfile` ya incluye Java para el entorno containerizado.

Si se quieren generar imagenes normalizadas a `224x224` en escala de grises:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline.run_pipeline --all --write-images
```

## Salidas

El pipeline genera artefactos en `ml/data/processed`:

- `manifest_raw.csv`: inventario de imagenes ingestadas.
- `manifest_clean.csv`: registros validos tras limpieza.
- `manifest_rejected.csv`: registros rechazados y motivo.
- `manifest_transformed.csv`: metadata lista para entrenamiento.
- `analysis_report.json`: resumen analitico del dataset.

## Modelo de IA

El proyecto incluye un modelo supervisado para clasificar radiografias de torax en `NORMAL`,
`PNEUMONIA` y `COVID19`. El entrenamiento se ejecuta con:

```powershell
.\.venv\Scripts\python.exe -m ml.models.train_radiography_model
```

El modelo se guarda en `ml/model_artifacts/radiography_classifier` junto con metricas, matriz de
confusion y ficha tecnica. La justificacion esta documentada en `docs/specs/ai_model_sdd.md`.

Ejemplo de inferencia desde la API:

```http
POST /api/v1/predict/radiography
Content-Type: application/json

{
  "image_ref": "ml/data/Dataset/test/NORMAL/NORMAL(1266).jpg"
}
```

## Especificaciones SDD

- [docs/specs/sdd_overview.md](docs/specs/sdd_overview.md)
- [docs/specs/data_pipeline_sdd.md](docs/specs/data_pipeline_sdd.md)
- [docs/specs/ai_model_sdd.md](docs/specs/ai_model_sdd.md)
- [docs/specs/api_inference_sdd.md](docs/specs/api_inference_sdd.md)
- [docs/specs/persistence_sdd.md](docs/specs/persistence_sdd.md)
- [docs/specs/infra_orchestration_sdd.md](docs/specs/infra_orchestration_sdd.md)
- [docs/specs/system_sdd.md](docs/specs/system_sdd.md)

## Bases de datos

- NeonDB/PostgreSQL: guarda tablas estructuradas del manifest, calidad y resumen.
- MongoDB: guarda logs del pipeline y documentos de salida.

Las conexiones se configuran en `.env` usando las variables de `.env.example`.

## Notebooks

Los notebooks del flujo estan en `ml/notebooks`:

- `01_ingesta.ipynb`
- `02_limpieza_calidad.ipynb`
- `03_transformacion.ipynb`
- `04_analisis.ipynb`

Dependencias opcionales para abrirlos en Jupyter:

```powershell
.\.venv\Scripts\python.exe -m pip install ".[notebooks]"
```

# Sistema Inteligente de Soporte Hospitalario

Proyecto para clasificar radiografias de torax en `NORMAL`, `PNEUMONIA` y `COVID19`, con una
salida conservadora `ANOMALIA_NO_CUBIERTA` cuando la imagen no encaja de forma fiable con las
clases entrenadas.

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

El proyecto incluye modelos supervisados para clasificar radiografias de torax en `NORMAL`,
`PNEUMONIA` y `COVID19`. En inferencia puede devolver `ANOMALIA_NO_CUBIERTA` si la politica de
decision detecta baja confianza, poca separacion entre clases o una imagen fuera del perfil
calibrado. Esta salida no diagnostica cancer ni otras patologias; solo evita forzar COVID19 o
PNEUMONIA cuando el modelo no tiene evidencia fiable. El entrenamiento integrado en la pipeline se
ejecuta con:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline.run_pipeline --train-models
```

Esto entrena:

- MLP neuronal: capas densas con `ReLU`, `Adam` y parada temprana interna.
- CNN con TensorFlow/Keras: `Conv2D`, `MaxPooling2D`, `Dropout`, `Dense`, `softmax`,
  `Adam`, `sparse_categorical_crossentropy` y hasta 30 epochs con `EarlyStopping`.

Tambien se puede entrenar cada modelo por separado:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline.run_pipeline --train-mlp
.\.venv\Scripts\python.exe -m src.pipeline.run_pipeline --train-cnn --epochs 30
```

Si se quiere regenerar el baseline lineal anterior:

```powershell
.\.venv\Scripts\python.exe -m ml.models.train_radiography_model --model-kind baseline
```

La API usa un ensemble CNN+MLP si existen ambos artefactos entrenados; esto reduce falsos `NORMAL`
o `COVID19` en casos de `PNEUMONIA`. Si se define `RADIOGRAPHY_MODEL_PATH`, se fuerza un modelo
concreto y se desactiva el ensemble automatico.

Cada modelo guarda metricas, matriz de confusion, politica de decision y ficha tecnica en su carpeta de
`ml/model_artifacts`. La justificacion esta documentada en
`docs/specs/003-modelo-ia-radiografias/spec.md`, en
`docs/specs/008-deteccion-anomalias-no-cubiertas/spec.md` y en el notebook de accuracy neuronal.

El DAG de Airflow ejecuta tambien el reentrenamiento MLP y CNN tras completar la fase de analisis del
pipeline, escribiendo los modelos actualizados en `radiography_classifier_mlp` y
`radiography_classifier_cnn`.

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

## Docker Compose

El `docker-compose.yml` reutiliza una unica imagen hospitalaria para los servicios de Airflow:
`hospital-support-airflow:latest`. Aunque existan `airflow-init`, `airflow-webserver` y
`airflow-scheduler`, los tres apuntan a la misma imagen para evitar crear tres imagenes distintas.
El servicio web de la aplicacion esta en el perfil `app` y usa su propia imagen solo si se arranca
ese perfil.

## Notebooks

Los notebooks del flujo estan en `ml/notebooks`:

- `01_ingesta.ipynb`
- `02_limpieza_calidad.ipynb`
- `03_transformacion.ipynb`
- `04_analisis.ipynb`
- `05_modelo_red_neuronal_accuracy.ipynb`

Dependencias opcionales para abrirlos en Jupyter:

```powershell
uv sync --extra notebooks
```

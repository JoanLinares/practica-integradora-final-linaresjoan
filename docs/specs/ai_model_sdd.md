# Especificacion SDD: Modelo de Inteligencia Artificial

## Problema funcional

El sistema implementa un modelo de IA para clasificar radiografias de torax en tres clases
clinicas:

- `NORMAL`: paciente sin signos radiograficos de neumonia o COVID-19 en el dataset.
- `PNEUMONIA`: paciente con signos compatibles con neumonia.
- `COVID19`: paciente con signos compatibles con COVID-19.

El objetivo no es emitir un diagnostico clinico final, sino aportar una prediccion automatizada de
soporte a decision dentro del sistema hospitalario.

## Modelo seleccionado

Se implementa un clasificador supervisado multiclase basado en `scikit-learn`:

- Extraccion de caracteristicas desde imagenes en escala de grises.
- Redimensionado a `64x64` para obtener una entrada homogenea.
- Pixeles normalizados en rango `0..1`.
- Histograma de intensidades y estadisticos de textura por gradiente.
- `StandardScaler` para normalizar las caracteristicas.
- `SGDClassifier` con perdida logistica y `class_weight="balanced"`.

## Justificacion tecnica

Este modelo cumple el requisito academico de IA porque aprende una relacion entre radiografias y
clases clinicas a partir de ejemplos etiquetados. Se ha elegido como baseline porque:

- Es reproducible y entrenable en CPU dentro del entorno Python 3.13 del proyecto.
- No requiere GPU ni dependencias incompatibles con la version actual de Python.
- Permite guardar un artefacto real de modelo (`.pkl`) y usarlo desde la API.
- Es suficientemente explicable para documentar errores mediante metricas y matriz de confusion.
- El balanceo de clases reduce el sesgo producido por el mayor numero de imagenes de neumonia.

## Entrenamiento

El entrenamiento se ejecuta desde la raiz del proyecto:

```powershell
.\.venv\Scripts\python.exe -m ml.models.train_radiography_model
```

El script usa `ml/data/processed/manifest_clean.csv`, generado por el pipeline de datos, y respeta
las particiones ya existentes:

- `train`: entrenamiento del modelo.
- `test`: evaluacion final.

## Artefactos generados

Los resultados se guardan en `ml/model_artifacts/radiography_classifier`:

- `radiography_classifier.pkl`: modelo entrenado y metadatos.
- `metrics.json`: metricas globales y reporte por clase.
- `confusion_matrix.csv`: matriz de confusion.
- `model_card.md`: ficha explicativa del modelo.

## Integracion con la API

El endpoint `POST /api/v1/predict/radiography` utiliza el modelo entrenado cuando recibe un JSON con
`image_ref`:

```json
{
  "image_ref": "ml/data/Dataset/test/NORMAL/NORMAL(1266).jpg"
}
```

La respuesta incluye la clase predicha, confianza y probabilidades por clase.

## Limitaciones

El modelo es un baseline academico. Para una implantacion clinica real seria necesario comparar con
CNN o transfer learning, validar con datos externos, analizar sesgos del dataset y revisar los
errores con especialistas sanitarios.

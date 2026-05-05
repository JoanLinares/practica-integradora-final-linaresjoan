# Diario de Desarrollo con IA

## Herramienta utilizada

- Herramienta: Codex de OpenAI.
- Motivo de eleccion: permite revisar el repositorio, crear codigo, modificar estructura del proyecto y documentar decisiones tecnicas dentro del mismo flujo de trabajo.

## Registro 2026-04-27-001

### Prompt recibido

El equipo solicita montar el pipeline de datos del proyecto, crear notebooks de Jupyter para ingesta, limpieza, transformacion y analisis, usar MongoDB para logs y outputs, NeonDB para almacenamiento estructurado, y empezar a documentar profesionalmente los prompts del desarrollo asistido por IA.

### Interpretacion tecnica

Se interpreta que el proyecto necesita una base reproducible para el bloque de Big Data y procesamiento de datos. La solucion debe separar codigo reutilizable y notebooks, para que los notebooks sirvan como evidencia pedagogica y visual, pero la logica principal viva en modulos mantenibles.

### Resultado generado

- Se crea el paquete `src.pipeline`.
- Se implementan fases de ingesta, limpieza, transformacion y analisis.
- Se preparan integraciones con MongoDB y NeonDB usando las variables de entorno existentes.
- Se define configuracion del pipeline en `config/pipeline.yaml`.
- Se preparan notebooks por fase en `ml/notebooks`.
- Se crea una especificacion SDD en `docs/specs/data_pipeline_sdd.md`.

### Decisiones tomadas

- Mantener el dataset original intacto.
- Guardar artefactos procesados en `ml/data/processed`, que queda fuera de git.
- Usar CSV y JSON como artefactos intermedios por ser simples, auditables y faciles de abrir.
- Usar PySpark como opcion adicional para justificar procesamiento escalable.
- Guardar logs en MongoDB para simular trazabilidad operativa hospitalaria.
- Guardar manifests y resumenes en NeonDB/PostgreSQL como datos estructurados consultables.

### Casos donde la IA acerto

- Identifico que el dataset real estaba en `ml/data/Dataset`.
- Propuso separar notebooks y codigo fuente para evitar duplicacion.
- Detecto que Docker usaba Python 3.11 mientras el proyecto declara Python 3.13.

### Casos que requieren revision humana

- Validar que las credenciales reales de NeonDB y MongoDB esten correctamente configuradas en `.env`.
- Confirmar si el profesor espera guardar imagenes transformadas fisicamente o si basta con metadata de transformacion.
- PySpark requiere Java en ejecucion local; el contenedor queda preparado con OpenJDK para cubrir este requisito en despliegue.

### Impacto estimado en productividad

La IA acelera la creacion de la estructura inicial del pipeline, documentacion y notebooks. El ahorro principal esta en pasar rapidamente de una carpeta con datos a un flujo reproducible y explicable. Aun asi, el equipo debe validar resultados, revisar la memoria tecnica y adaptar la explicacion a la presentacion final.

## Registro 2026-04-28-001

### Prompt recibido

El equipo solicita completar el bloque de Modelo de Inteligencia Artificial del enunciado, creando un modelo real, entrenandolo dentro de la carpeta `ml` y dejando el prompt documentado de forma profesional.

### Interpretacion tecnica

Se interpreta que el proyecto ya cumple la parte de procesamiento de datos, pero necesita evidenciar un modelo de IA entrenado, justificado y conectado al sistema. Dado que el entorno usa Python 3.13 y TensorFlow no esta disponible para esa version en la configuracion del proyecto, se opta por un baseline supervisado con `scikit-learn`.

### Resultado generado

- Se crea `ml/models/train_radiography_model.py` para entrenar el modelo con el manifest limpio.
- Se crea `ml.models.radiography_classifier` para centralizar la extraccion de caracteristicas y la carga del artefacto entrenado.
- Se crea `src.services.radiography_inference_service` para que la API consuma el modelo desde la capa de servicios.
- Se conecta `POST /api/v1/predict/radiography` con el modelo entrenado.
- Se documenta la justificacion en `docs/specs/ai_model_sdd.md`.
- Se actualiza `README.md` con comandos de entrenamiento e inferencia.

### Decisiones tomadas

- Usar un clasificador `SGDClassifier` con perdida logistica como baseline academico reproducible.
- Entrenar con imagenes de `train` y evaluar con `test`, respetando la particion original del dataset.
- Extraer caracteristicas de imagen en escala de grises, histograma de intensidades y textura por gradiente.
- Guardar el modelo, metricas, matriz de confusion y ficha tecnica en `ml/model_artifacts/radiography_classifier`.
- Mantener la advertencia de que el sistema es soporte a decision y no diagnostico clinico final.

### Casos donde la IA acerto

- Detecto que TensorFlow no era la mejor opcion inmediata por la version Python del proyecto.
- Aprovecho el pipeline ya existente en lugar de duplicar la preparacion de datos.
- Conecto el entrenamiento con una inferencia API real, cerrando el ciclo de IA.

### Casos que requieren revision humana

- Revisar las metricas finales y explicar posibles errores por clase en la presentacion.
- Valorar si el profesor espera una CNN; en ese caso, seria recomendable cambiar a Python 3.11 o usar un entorno especifico para TensorFlow/PyTorch.
- Validar clinicamente las predicciones solo como ejemplo academico, no como diagnostico real.

### Impacto estimado en productividad

La IA permite pasar de un endpoint simulado a un modelo entrenable y documentado en poco tiempo. El equipo conserva la responsabilidad de interpretar metricas, justificar limitaciones y adaptar el discurso tecnico al formato de evaluacion.

## Registro 2026-05-05-001

### Prompt recibido

El equipo indica que la migracion de NeonDB no funciona correctamente y solicita crear las migraciones
en `src/database/neondb/migrations`, anadir las dependencias necesarias si hiciera falta y corregir
el almacenamiento de imagenes para que no se suban rutas absolutas locales como
`C:\Users\joanl\...`. Tambien se pide que la informacion quede guardada en formato Big Data,
siguiendo un modelo dimensional con tablas de dimensiones y hechos.

### Modelo utilizado

- Herramienta: Codex de OpenAI.
- Modelo: Codex basado en GPT-5.
- Uso: revision del repositorio, ajuste de migraciones Alembic, modificacion del pipeline y
  documentacion de la decision tecnica.

### Interpretacion tecnica

Se interpreta que el problema no es solo ejecutar Alembic, sino evitar que la base de datos
compartida almacene rutas locales dependientes del ordenador de un miembro del equipo. En un
contexto Big Data, las imagenes deben permanecer en almacenamiento de ficheros u objeto, mientras
que NeonDB/PostgreSQL debe guardar metadata estructurada, claves estables y referencias portables.

### Resultado generado

- Se ajusta `src/database/neondb/migrations/env.py` para cargar `.env` al ejecutar Alembic.
- Se crea la configuracion Alembic en `src/database/neondb/alembic.ini`.
- Se crea la migracion `0001_create_star_schema.py` con el esquema dimensional `warehouse`.
- Se crea la migracion `0002_replace_local_image_paths.py` para eliminar `source_path` de
  `warehouse.dim_image` y usar `storage_provider` y `storage_key`.
- Se crea la migracion `0003_replace_transformed_image_paths.py` para sustituir
  `transformed_path` por `transformed_storage_key`.
- Se actualiza el pipeline para generar `relative_path`, `storage_provider`, `storage_key` y
  `transformed_storage_key`.
- Se actualiza la carga a NeonDB para no subir columnas locales como `source_path` o
  `transformed_path`.
- Se implementa carga al modelo dimensional `warehouse` desde el manifest transformado.

### Decisiones tomadas

- Mantener `source_path` solo como dato local dentro de los CSV del pipeline cuando sea necesario
  para entrenar o abrir imagenes desde el ordenador que ejecuta el proceso.
- No persistir rutas absolutas locales en NeonDB, porque rompen la reproducibilidad y pueden
  afectar al resto del equipo.
- Usar `image_id` y `sha256` como identificadores estables de imagen.
- Usar `relative_path` y `storage_key` como referencias portables para que otro companero pueda
  resolver las imagenes en su propio entorno.
- Separar metadata estructurada en tablas dimensionales: `dim_image`, `dim_label`, `dim_split`,
  `dim_quality_status`, `fact_image_quality` y `fact_image_transform`.
- Validar que las dependencias necesarias para este bloque estan declaradas en el proyecto:
  `alembic`, `SQLAlchemy`, `python-dotenv` y `psycopg2-binary`.

### Casos donde la IA acerto

- Detecto que ejecutar `env.py` directamente no es el flujo correcto y que debe usarse Alembic.
- Identifico que Alembic no estaba cargando `.env`, por eso no encontraba `NEON_DATABASE_URL`.
- Detecto el riesgo de subir rutas absolutas locales de imagenes a una base compartida.
- Propuso una referencia portable mediante `storage_provider`, `storage_key`, `relative_path`,
  `image_id` y `sha256`.
- Cargo la metadata en un esquema Big Data dimensional en lugar de depender solo de tablas planas.

### Casos que requieren revision humana

- Decidir si en despliegue final las imagenes se quedaran en el dataset local, en un volumen Docker
  compartido o en almacenamiento tipo MinIO/S3.
- Confirmar si el profesor espera que se guarden las imagenes transformadas fisicamente o si basta
  con guardar la referencia `transformed_storage_key`.
- Revisar que `.env` no se suba al repositorio porque contiene credenciales reales.
- Validar con el companero que su dataset conserva la misma estructura relativa de carpetas.

### Impacto estimado en productividad

La IA ayudo a convertir una migracion que inicialmente fallaba en un flujo reproducible con Alembic
y un esquema dimensional mas cercano a una arquitectura Big Data real. Tambien redujo el riesgo de
dependencias locales entre miembros del equipo al evitar rutas absolutas en NeonDB.

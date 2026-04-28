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

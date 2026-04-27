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

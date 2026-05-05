# Especificacion SDD: Pipeline de Datos de Radiografias

## Descripcion funcional

El sistema debe procesar el dataset de radiografias de torax almacenado en `ml/data/Dataset`, organizado por particiones `train` y `test`, y por clases clinicas `NORMAL`, `PNEUMONIA` y `COVID19`.

El pipeline cubre cuatro fases:

1. Ingesta: lectura automatica de imagenes y generacion de un manifest estructurado.
2. Limpieza y calidad: validacion de imagenes, metadatos, clases esperadas, ficheros vacios y duplicados.
3. Transformacion: preparacion de metadata para entrenamiento, asignacion de `class_id`, tamano objetivo y formato de entrada.
4. Analisis: resumen de distribucion de clases, splits, tamanos de fichero y dimensiones.

## Inputs

- Dataset local de imagenes en `ml/data/Dataset`.
- Variables de entorno de `.env` para NeonDB y MongoDB.
- Configuracion funcional en `config/pipeline.yaml`.

## Outputs

- `ml/data/processed/manifest_raw.csv`
- `ml/data/processed/manifest_clean.csv`
- `ml/data/processed/manifest_rejected.csv`
- `ml/data/processed/manifest_transformed.csv`
- `ml/data/processed/analysis_report.json`
- Tablas estructuradas en NeonDB cuando `NEON_DATABASE_URL` esta configurado.
- Logs y outputs documentales en MongoDB cuando `MONGO_URI` esta configurado.
- NeonDB no debe almacenar rutas absolutas locales de imagenes. Los datos compartidos usan
  `storage_provider`, `storage_key`, `relative_path`, `image_id` y `sha256`.
- El manifest transformado se carga tambien en el esquema dimensional `warehouse`, con
  dimensiones de imagen, etiqueta, split y calidad, y hechos de calidad y transformacion.

## Restricciones tecnicas

- No modificar el dataset original.
- Mantener los artefactos procesados en `ml/data/processed`.
- Usar MongoDB para logs y outputs no estructurados.
- Usar NeonDB/PostgreSQL para datos estructurados.
- Guardar imagenes fuera de la base de datos. La base guarda referencias portables, no rutas
  locales como `C:\Users\...`.
- Incluir una opcion de analisis escalable con PySpark.
- Ejecutar PySpark con Java disponible, ya sea instalado localmente o incluido en Docker.
- El pipeline debe poder ejecutarse desde CLI y desde notebooks.

## Restricciones de negocio

- Las clases validas son `NORMAL`, `PNEUMONIA` y `COVID19`.
- La salida debe ser interpretable para un entorno sanitario.
- Los registros corruptos, incompletos o duplicados deben quedar trazados, no borrados silenciosamente.
- El sistema no emite diagnosticos clinicos finales; prepara datos para soporte a decision.

## Criterios de aceptacion

- El pipeline genera un manifest con todas las imagenes encontradas en `train` y `test`.
- El pipeline separa registros aceptados y rechazados con motivo de rechazo.
- El pipeline crea metadata lista para entrenamiento con `class_id`, tamano objetivo y formato.
- El pipeline genera un informe JSON con distribucion por clase y split.
- Si hay conexion configurada, NeonDB recibe tablas estructuradas del pipeline.
- Si hay conexion configurada, MongoDB recibe logs y outputs.
- Los notebooks reproducen las fases principales sin duplicar la logica del codigo fuente.

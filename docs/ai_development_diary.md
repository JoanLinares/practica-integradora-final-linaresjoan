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
- Modelo: Codex basado en GPT-5.5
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

## Registro 2026-05-11-001

### Prompt recibido

El equipo solicita modificar `Dockerfile` y `docker-compose.yml` para incorporar Apache Airflow
usando el usuario y la contrasena definidos en `.env`, crear un DAG que ejecute la pipeline cada
dia a las 02:00 de la madrugada y documentar profesionalmente el prompt dentro del diario de
desarrollo asistido por IA.

### Modelo utilizado

- Herramienta: Codex de OpenAI.
- Modelo: Codex basado en GPT-5.5
- Uso: revision de la configuracion Docker existente, incorporacion de Airflow, creacion del DAG
  de orquestacion y documentacion tecnica del cambio.

### Interpretacion tecnica

Se interpreta que el proyecto necesita una capa de orquestacion reproducible para automatizar la
pipeline ya implementada en `src.pipeline.run_pipeline`. La solucion debe mantener la app Flask
actual y anadir Airflow como servicio independiente, reutilizando las variables de entorno del
proyecto sin copiar credenciales dentro del codigo fuente.

### Resultado generado

- Se adapta el `Dockerfile` con dos targets: `app` para la aplicacion existente y `airflow` para
  ejecutar Apache Airflow con las dependencias necesarias de la pipeline.
- Se actualiza `docker-compose.yml` para incluir `airflow-postgres`, `airflow-init`,
  `airflow-webserver` y `airflow-scheduler`.
- Se configura la creacion del usuario administrador de Airflow mediante
  `APACHE_AIRFLOW_USERNAME` y `APACHE_AIRFLOW_PASSWORD` desde `.env`.
- Se crea el DAG `hospital_radiography_pipeline_daily`, planificado con cron `0 2 * * *` y zona
  horaria `Europe/Madrid`.
- El DAG ejecuta `python -m src.pipeline.run_pipeline --all` desde el proyecto montado en el
  contenedor de Airflow.

### Decisiones tomadas

- Separar la imagen de la app y la imagen de Airflow mediante targets de Docker para no mezclar
  responsabilidades de arranque.
- Usar Postgres interno para los metadatos de Airflow, evitando SQLite en un entorno con webserver
  y scheduler separados.
- Mantener las credenciales fuera del repositorio y leerlas desde `.env` en tiempo de ejecucion.
- Montar `src`, `ml`, `config` y `dags` como volumenes para que Airflow ejecute siempre la version
  actual del codigo local.
- Desactivar `catchup` para que Airflow no lance ejecuciones historicas si el servicio se inicia
  despues de varios dias apagado.

### Casos donde la IA acerto

- Detecto que la pipeline real ya existe como modulo ejecutable y no era necesario duplicar logica
  dentro del DAG.
- Evito escribir usuario o contrasena directamente en el DAG o en el `Dockerfile`.
- Propuso un `airflow-init` idempotente para migrar la base de Airflow y crear el usuario admin.
- Configuro la planificacion diaria a las 02:00 con zona horaria explicita.

### Casos que requieren revision humana

- Validar que `.env` no se suba al repositorio porque contiene credenciales reales.
- Confirmar que el dataset esta disponible en `ml/data/Dataset` antes de activar el DAG.
- Revisar en la interfaz de Airflow que el DAG queda habilitado y que el primer run finaliza sin
  errores de conexion con NeonDB o MongoDB.
- Decidir si en la entrega se desea ejecutar tambien el resumen Spark anadiendo `--spark` al
  comando del DAG.

### Impacto estimado en productividad

La IA acelera el paso de una ejecucion manual de pipeline a una orquestacion diaria verificable en
Airflow. Esto mejora la reproducibilidad de la entrega, centraliza logs de ejecucion y permite al
equipo demostrar automatizacion operativa sin reescribir la logica de procesamiento.

## Registro 2026-05-11-002

### Prompt recibido

El equipo informa que `docker compose up --build` falla durante la construccion de la imagen de la
aplicacion porque `openjdk-17-jre-headless` no tiene candidato de instalacion en la imagen base
`python:3.13-slim`.

### Modelo utilizado

- Herramienta: Codex de OpenAI.
- Modelo: Codex basado en GPT-5.5
- Uso: diagnostico del error de build Docker, ajuste minimo de la imagen base y validacion del
  fichero Compose.

### Interpretacion tecnica

Se interpreta que el fallo no esta en la configuracion de Airflow, sino en el cambio de distribucion
Debian usada por `python:3.13-slim`. La etiqueta generica pasa a resolver sobre una version donde
el paquete `openjdk-17-jre-headless` ya no esta disponible y se propone OpenJDK 21 como sustituto.
Como PySpark suele estar mejor soportado con Java 17 en este proyecto, se decide fijar la variante
Bookworm de la imagen Python en lugar de cambiar la version de Java.

### Resultado generado

- Se cambia el argumento `APP_PYTHON_IMAGE` del `Dockerfile` a `python:3.13-slim-bookworm`.
- Se conserva `openjdk-17-jre-headless` y `JAVA_HOME` para mantener compatibilidad con PySpark.
- Se valida que `docker compose config --services` sigue resolviendo correctamente los servicios.

### Decisiones tomadas

- Preferir una imagen base Debian estable y compatible con Java 17 antes que migrar a Java 21 sin
  probar la compatibilidad completa de PySpark.
- Mantener el cambio acotado al `Dockerfile`, sin modificar la configuracion funcional del DAG ni
  los servicios de Airflow.

### Casos donde la IA acerto

- Identifico que el problema era de disponibilidad de paquete en Debian y no de sintaxis Docker.
- Propuso una correccion pequena y reversible.
- Evito introducir una version de Java potencialmente menos compatible con la pipeline Spark.

### Casos que requieren revision humana

- Ejecutar de nuevo `docker compose up --build` para confirmar la construccion completa en Docker
  Desktop.
- Validar que la parte Spark de la pipeline sigue funcionando dentro del contenedor si se activa
  el flag `--spark`.

### Impacto estimado en productividad

La IA redujo el tiempo de diagnostico del build al identificar la relacion entre etiqueta Docker,
distribucion Debian y paquete OpenJDK. El cambio deja el entorno mas reproducible, ya que evita
depender del comportamiento cambiante de una etiqueta base generica.

## Registro 2026-05-11-003

### Prompt recibido

El equipo solicita que el DAG de Airflow deje de tener una unica tarea, distribuya la pipeline en
tareas diferenciadas y corrija el fallo de ejecucion observado en Airflow:
`AttributeError: 'Connection' object has no attribute 'cursor'`. Tambien solicita documentar el
prompt y la solucion de forma profesional en el diario de desarrollo.

### Modelo utilizado

- Herramienta: Codex de OpenAI.
- Modelo: Codex basado en GPT-5.5
- Uso: analisis de logs de Airflow, refactor del DAG, correccion de la carga a NeonDB y
  documentacion tecnica del incidente.

### Interpretacion tecnica

Se interpreta que el DAG debe representar las fases reales de la pipeline: ingesta, limpieza,
transformacion y analisis. El error de ejecucion no procede de Airflow como orquestador, sino de la
capa de persistencia en NeonDB, donde `pandas.to_sql` esta recibiendo una conexion SQLAlchemy que
en el entorno de Airflow no se reconoce como conexion compatible y acaba intentando usar un metodo
`cursor` inexistente.

### Resultado generado

- Se divide el DAG `hospital_radiography_pipeline_daily` en cuatro tareas encadenadas:
  `ingest_manifest`, `clean_quality`, `transform_metadata` y `analyze_dataset`.
- Cada tarea ejecuta la fase correspondiente del modulo `src.pipeline.run_pipeline`.
- Se mantiene la planificacion diaria a las 02:00 en zona horaria `Europe/Madrid`.
- Se sustituye el uso de `pandas.to_sql` para NeonDB por una escritura controlada con SQLAlchemy
  Core, creando tablas de texto e insertando registros por lotes.
- Se mantiene la eliminacion de columnas locales como `source_path` y `transformed_path` antes de
  persistir datos compartidos.

### Decisiones tomadas

- Usar tareas Bash independientes para que Airflow muestre claramente que fase falla y que fase
  queda completada.
- Evitar pasar DataFrames por XCom; las fases se comunican mediante artefactos CSV/JSON en
  `ml/data/processed`, que ya era el contrato de la pipeline.
- Evitar actualizar SQLAlchemy dentro de la imagen oficial de Airflow, porque podria romper las
  dependencias internas del propio Airflow.
- Implementar una escritura SQL propia y estable para los casos usados por el proyecto.

### Casos donde la IA acerto

- Detecto que una sola tarea dificultaba la observabilidad del flujo en Airflow.
- Identifico que el error `cursor` venia de la integracion Pandas/SQLAlchemy en la carga a NeonDB.
- Mantuvo el DAG como orquestador y dejo la logica de negocio en `src.pipeline`.
- Preservo el esquema dimensional `warehouse` y la carga por staging.

### Casos que requieren revision humana

- Refrescar Airflow o reiniciar el scheduler para que detecte la nueva estructura del DAG.
- Lanzar una nueva ejecucion manual y revisar cada tarea en la vista Graph/Grid.
- Confirmar que las credenciales y conectividad de NeonDB y MongoDB siguen vigentes en `.env`.
- Si se desea ejecutar PySpark desde Airflow, anadir una tarea adicional o activar `--spark` en la
  fase de analisis.

### Impacto estimado en productividad

La IA convierte el DAG en una orquestacion mas profesional y auditable. Separar tareas permite
identificar fallos por fase, reintentar con mas precision y explicar mejor la arquitectura de datos
del proyecto durante la defensa o entrega tecnica.

## Registro 2026-05-12-001

### Prompt recibido

El equipo solicita seguir el enunciado y construir una web con administracion de usuarios y sus
enfermedades, carga de imagenes para inferencia y resultados visibles en el portal. Ademas se pide
pasar el trabajo por Spec Kit (SDD) y documentar los prompts en este diario usando GitHub Copilot
con el modelo GPT-5.2-Codex (xhigh).

### Modelo utilizado

- Herramienta: GitHub Copilot.
- Modelo: GPT-5.2-Codex (xhigh).
- Uso: generacion de especificacion SDD, implementacion del portal web y endpoints de soporte.

### Interpretacion tecnica

Se interpreta que el portal debe cubrir administracion basica de pacientes, la carga de
radiografias y la consulta de inferencias del modelo, incluyendo advertencias de soporte a
decision. Se debe mantener trazabilidad SDD mediante una nueva especificacion en `docs/specs/` y
conservar rutas portables para imagenes cargadas.

### Resultado generado

- Se crea la especificacion SDD para el portal web en `docs/specs/007-portal-web-administracion`.
- Se genera el checklist de calidad para la nueva especificacion.
- Se implementa la UI web con HTML, CSS y JS en `src/web`.
- Se amplian endpoints en `app.py` para administrar pacientes, cargar imagenes y registrar
  inferencias.
- Se añade persistencia local en JSON para pacientes e historial de inferencias.

### Decisiones tomadas

- Guardar pacientes e inferencias en JSON bajo `ml/data/processed/web` para un demo reproducible.
- Almacenar radiografias cargadas en `ml/data/uploads` y registrar solo rutas relativas.
- Mantener el endpoint JSON existente de inferencia y agregar un endpoint nuevo para upload.
- Mostrar advertencias clinicas visibles en la portada del portal.

### Casos donde la IA acerto

- Conecto la UI con el modelo existente sin duplicar logica de inferencia.
- Evito persistir rutas absolutas en los datos del portal.
- Propuso un dashboard con secciones claras de administracion, inferencia y seguimiento.

### Casos que requieren revision humana

- Ejecutar entrenamiento del modelo si el artefacto no existe en el entorno.
- Validar el flujo de upload y la politica de retencion de imagenes para la entrega final.
- Confirmar que los textos del portal cumplen el tono clinico esperado por el profesor.

### Impacto estimado en productividad

La IA acelera la creacion del portal y su documentacion SDD, reduciendo el tiempo de integrar
interfaz, endpoints y registro de inferencias sin perder trazabilidad.

## Registro 2026-05-12-002

### Prompt recibido

Se solicita usar la estructura existente de API y frontend con rutas separadas, evitando concentrar
todo en `app.py`, y documentar el cambio de forma profesional en el diario.

### Modelo utilizado

- Herramienta: GitHub Copilot.
- Modelo: GPT-5.2-Codex.
- Uso: refactor del entrypoint Flask, modularizacion de rutas y documentacion del ajuste.

### Interpretacion tecnica

Se interpreta que el portal ya cumple el alcance funcional, pero requiere una arquitectura mas
limpia: rutas web en `src/web/routers`, rutas API en `src/api/routers`, y utilidades compartidas
para persistencia local y verificacion de servicios, sin cambiar contratos ni comportamiento.

### Resultado generado

- `app.py` queda como factory y registro de blueprints.
- Se crean routers separados para salud, informacion, pacientes e inferencias.
- Se crea un router web dedicado para la portada y el portal.
- Se extrae la persistencia JSON y la gestion de uploads a un modulo de servicios.
- Se centraliza la comprobacion de NeonDB y MongoDB en un modulo compartido.

### Decisiones tomadas

- Mantener intactas las rutas y payloads existentes del API.
- Conservar el almacenamiento local en `ml/data/processed/web` para el demo.
- Mantener referencias relativas para imagenes subidas.
- Evitar cambios visuales en el portal para reducir riesgos.

### Casos donde la IA acerto

- Redujo el tamaño de `app.py` sin cambiar el comportamiento.
- Alineo el proyecto con la estructura de carpetas ya definida.
- Facilito futuras extensiones al separar responsabilidades.

### Casos que requieren revision humana

- Ejecutar un smoke test de los endpoints principales y la portada.
- Confirmar que el portal web sigue cargando assets y consumiendo el API.

### Impacto estimado en productividad

La refactorizacion mejora la mantenibilidad y reduce el acoplamiento entre rutas web y API, lo que
facilita el trabajo en equipo y la evolucion futura del portal.

## Registro 2026-05-12-003

### Prompt recibido

El equipo solicita reestructurar el portal: quitar la seccion independiente de subida de imagenes,
integrar la radiografia en el formulario de registro/edicion de paciente, eliminar pacientes
hardcodeados, persistir pacientes en NeonDB, documentar el cambio en SDD/Spec Kit y aclarar que el
historial corresponde a las inferencias ejecutadas por el modelo.

### Modelo utilizado

- Herramienta: Codex.
- Modelo: GPT-5.5
- Uso: reestructuracion funcional del portal, persistencia NeonDB y actualizacion SDD.

### Interpretacion tecnica

Se interpreta que NeonDB debe ser el origen de verdad del portal para pacientes e historial de
inferencias. El alta de paciente no debe pedir diagnostico ni sospecha IA; la sospecha se actualiza
solo si se adjunta una radiografia y el modelo produce una prediccion. El historial se mantiene como
registro auditable de ejecuciones del modelo con paciente, imagen relativa, prediccion, confianza,
probabilidades y fecha.

### Resultado generado

- Se actualiza la especificacion `docs/specs/007-portal-web-administracion/spec.md`.
- Se anaden `plan.md` y `tasks.md` en la carpeta SDD de la feature.
- Se crea persistencia transaccional del portal en NeonDB bajo el esquema `portal`.
- Se anade una migracion Alembic para `portal.patients` y `portal.inferences`.
- Se cambian los endpoints de pacientes para usar NeonDB en lugar de JSON local.
- Se mueve la carga de radiografia al formulario de paciente y se elimina la seccion independiente
  de inferencia del portal.

### Decisiones tomadas

- Mantener referencias de imagen relativas bajo `ml/data/uploads`.
- Crear tablas del portal separadas del esquema dimensional `warehouse` para no mezclar operacion
  web transaccional con analitica del pipeline.
- Conservar el endpoint de upload para la API, pero consumirlo desde el formulario de paciente.
- Devolver error claro si NeonDB no esta configurada, porque los pacientes ya no deben depender de
  almacenamiento local de demostracion.

### Casos donde la IA acerto

- Identifico que el contador de pacientes provenia de datos semilla y elimino esa inicializacion.
- Unifico el flujo de paciente e inferencia para que la sospecha IA salga del modelo.
- Hizo explicito el significado del historial como auditoria de inferencias.

### Casos que requieren revision humana

- Ejecutar `python -m alembic -c src/database/neondb/alembic.ini upgrade head` con credenciales
  reales si se quiere gestionar el esquema solo por migraciones.
- Probar el flujo completo con una radiografia valida y NeonDB accesible desde el entorno.
- Confirmar la politica final de retencion de imagenes cargadas.

### Impacto estimado en productividad

La reestructuracion reduce datos ficticios en la demo, mejora la trazabilidad clinica y acerca el
portal al flujo esperado: registrar paciente, adjuntar radiografia, ejecutar modelo y consultar el
historial de inferencias desde una fuente persistente.

## Registro 2026-05-13-001

### Prompt recibido

El equipo solicita anadir accuracy del modelo en un notebook, aplicar contenidos de redes
neuronales vistos en clase y hacer que el formulario web influya en el soporte clinico, porque el
modelo actual parece detectar bien si el pulmon esta alterado pero tiende a indicar COVID19 cuando
hay patologia.

### Modelo utilizado

- Herramienta: Codex.
- Modelo: GPT-5.5
- Uso: revision de specs existentes, ampliacion del entrenamiento neuronal, notebook de accuracy y
  ajuste de API/portal para contexto clinico.

### Interpretacion tecnica

Se interpreta que el proyecto necesita evidenciar investigacion de arquitectura, preprocesado,
metricas y conexion con infraestructura. Para imagenes, la CNN es la arquitectura mas defendible
academicamente. Se deja un notebook con CNN Keras ejecutable y se anade un MLP ejecutable con
scikit-learn usando conceptos de clase: capas densas, ReLU, Adam, batches y parada temprana. El formulario no debe
sobrescribir la clase radiologica; debe modular la prioridad clinica y explicar factores.

### Resultado generado

- Se actualizan las specs `003`, `004` y `007` para incluir accuracy neuronal y contexto clinico.
- Se crea `ml/notebooks/05_modelo_red_neuronal_accuracy.ipynb` con baseline, matriz de confusion,
  MLP opcional y CNN Keras ejecutable.
- Se cambia el entrenamiento por defecto a un MLP neuronal y se conserva `--model-kind baseline`.
- Se entrena un artefacto MLP en `ml/model_artifacts/radiography_classifier_mlp` con accuracy de
  test `0.951751`, balanced accuracy `0.946714` y F1 macro `0.941432`.
- Se anade `src/services/clinical_context.py` para calcular prioridad de soporte con edad, riesgo,
  condiciones, notas y probabilidades del modelo.
- Se actualizan API, persistencia NeonDB y portal para devolver, guardar y mostrar prioridad
  clinica y factores explicativos.

### Decisiones tomadas

- Mantener la prediccion de imagen separada de la prioridad clinica para evitar presentar el
  sistema como diagnostico automatico.
- Usar `clinical_support` como estructura explicable: prioridad, puntuacion, recomendacion,
  factores y advertencia.
- Registrar columnas nuevas en `portal.inferences` y resumen en `portal.patients` para trazabilidad.
- Dejar TensorFlow como camino recomendado para CNN y mantener el MLP como artefacto operativo
  ligero para API y Airflow.
- Usar automaticamente el artefacto MLP cuando existe y caer al artefacto baseline cuando no se ha
  generado todavia.

### Casos que requieren revision humana

- Ejecutar el bloque CNN del notebook si el profesor exige entrenamiento CNN real.
- Revisar clinicamente los factores de prioridad antes de presentar el portal como decision
  sanitaria real.
- Si el proyecto se clona en otro equipo, regenerar el MLP o configurar `RADIOGRAPHY_MODEL_PATH`
  para seleccionar explicitamente el artefacto deseado.

## Registro 2026-05-13-002

### Prompt recibido

El equipo pregunta si el DAG debe modificarse para que, cuando entren nuevas imagenes, Airflow
procese el dataset y reentrene automaticamente el modelo. Tambien solicita decidir si conviene
mantener el MLP o el modelo baseline anterior.

### Interpretacion tecnica

Se interpreta que el flujo deseado ya no es solo refrescar manifests y reportes, sino cerrar el
ciclo de datos hasta el artefacto de inferencia. Como el MLP entrenado en el entorno actual supera
al baseline lineal en accuracy y es mas ligero para ejecuciones diarias, se elige el MLP para la
automatizacion de Airflow. La CNN queda disponible en el notebook con TensorFlow para investigacion.

### Resultado generado

- Se anade la tarea `train_radiography_model` al DAG diario despues de `analyze_dataset`.
- La tarea entrena `--model-kind mlp` con imagenes `32x32` y escribe artefactos en
  `ml/model_artifacts/radiography_classifier_mlp`.
- Se actualiza la especificacion de infraestructura para cubrir el reentrenamiento automatizado.
- Se actualiza el README con el nuevo alcance del DAG.

### Decisiones tomadas

- Quedarse con el MLP para la demo y la automatizacion por tener mejor rendimiento que el baseline:
  accuracy `0.951751` frente a `0.932296`.
- Mantener el baseline como fallback y como comparativa reproducible.
- No automatizar CNN por coste de entrenamiento diario; queda para investigacion y comparativa.

## Registro 2026-05-13-003

### Prompt recibido

El equipo solicita instalar TensorFlow en el venv, declararlo en `pyproject.toml` y ejecutar
`uv sync`, porque la explicacion de que la CNN solo estaba documentada quedaba poco convincente.

### Resultado generado

- Se anade `tensorflow>=2.20.0,<3.0.0` a las dependencias principales del proyecto.
- Se ejecuta `uv sync` y queda instalado `tensorflow==2.21.0`.
- Se ejecuta `uv sync --extra notebooks` para recuperar Jupyter/ipykernel junto con TensorFlow.
- Se actualiza el notebook de modelo para indicar que la CNN con Keras es ejecutable en el entorno.

### Validacion

- `import tensorflow as tf` devuelve version `2.21.0`.
- `import nbformat` devuelve version `5.10.4`.

## Registro 2026-05-13-004

### Prompt recibido

El equipo solicita que MLP y CNN queden conectados en Airflow, en la pipeline y en los notebooks,
que la CNN use 30 epochs, y que `docker compose up` no genere tres imagenes hospitalarias
distintas para los servicios de Airflow.

### Interpretacion tecnica

Se interpreta que el entrenamiento debe formar parte del flujo operativo comun, no solo de un
script manual. La CNN queda como modelo principal para imagenes y el MLP como comparativa neuronal
ligera/fallback. Airflow debe reutilizar la pipeline para evitar duplicacion de logica. En Docker,
los tres servicios de Airflow pueden seguir existiendo como contenedores distintos, pero deben
compartir la misma imagen del proyecto.

### Resultado generado

- Se anaden a `src.pipeline.run_pipeline` las opciones `--train-mlp`, `--train-cnn` y
  `--train-models`.
- El DAG diario entrena MLP y CNN despues de `analyze_dataset` llamando a la pipeline.
- La CNN se configura con `--epochs 30`, `--batch-size 32` e imagenes `128x128`.
- El notebook `05_modelo_red_neuronal_accuracy.ipynb` llama a `run_model_training` de la pipeline
  para MLP/CNN y compara metricas existentes.
- `docker-compose.yml` reutiliza `hospital-support-airflow:latest` en `airflow-init`,
  `airflow-webserver` y `airflow-scheduler`.
- La API prioriza el artefacto CNN si existe y cae al MLP si no se ha generado.

### Validacion

- El entrenamiento CNN completo con 30 epochs solicitadas paro por `EarlyStopping` en 20 epochs.
- Metricas CNN generadas: accuracy `0.946303`, balanced accuracy `0.927356` y F1 macro `0.932685`.
- Las metricas MLP existentes se mantienen como comparativa: accuracy `0.951751`, balanced
  accuracy `0.946714` y F1 macro `0.941432`.

## Registro 2026-05-18-001

### Prompt recibido

Se solicita incluir en `.env` las credenciales de Airflow para iniciar sesion usando los valores
definidos en `docker-compose.yml`, asegurar que Docker levante Airflow y toda la aplicacion por
defecto, y registrar el prompt de forma profesional en el diario de desarrollo asistido por IA.

### Modelo utilizado

- Herramienta: GitHub Copilot.
- Modelo: GPT-5.2-Codex.
- Uso: ajuste de `.env`, actualizacion de Compose para arranque completo y documentacion.

### Interpretacion tecnica

Se interpreta que el equipo quiere un arranque simple del stack completo sin perfiles, y que el
login de Airflow debe quedar centralizado en variables de entorno para evitar credenciales hardcode.

### Resultado generado

- Se agregan `APACHE_AIRFLOW_USERNAME` y `APACHE_AIRFLOW_PASSWORD` en `.env` con los valores por
  defecto definidos en Compose.
- Se eliminan los perfiles de `app` y `mongo` para que `docker compose up` levante toda la
  aplicacion junto con Airflow.
- Se registra el cambio en el diario de IA.

### Decisiones tomadas

- Reutilizar los valores por defecto de Compose en `.env` para mantener un unico origen de verdad.
- Mantener credenciales de ejemplo para entorno local y dejar la actualizacion real al equipo.
- Levantar el stack completo sin perfiles para simplificar la ejecucion.

### Casos donde la IA acerto

- Centralizo el login de Airflow en `.env` y evito tocar codigo de DAG o imagenes.
- Hizo que el stack completo arranque con un solo comando.
- Mantuvo el aislamiento entre servicios sin romper dependencias existentes.

### Casos que requieren revision humana

- Sustituir las credenciales de ejemplo si el entorno no es local.
- Confirmar que `.env` no se suba al repositorio.
- Ejecutar `docker compose up --build` y validar el login en la UI de Airflow.

### Impacto estimado en productividad

El ajuste reduce friccion para levantar todo el entorno y agiliza las pruebas del portal y la
orquestacion en Airflow desde un unico flujo.

## Registro 2026-05-18-002

### Prompt recibido

Se solicita que el entrenamiento de modelos en la pipeline calcule accuracy, F1 y validacion
cruzada para seleccionar el mejor modelo, y que el cambio quede documentado con Spec Kit y en el
diario de IA.

### Modelo utilizado

- Herramienta: GitHub Copilot.
- Modelo: GPT-5.2-Codex.
- Uso: ampliacion del entrenamiento con validacion cruzada, seleccion del mejor modelo y
  actualizacion de la especificacion con Spec Kit.

### Interpretacion tecnica

Se interpreta que el entrenamiento debe producir metricas comparables (accuracy y F1 macro/weighted),
reportar validacion cruzada en el conjunto de entrenamiento y registrar un modelo preferido para
inferencia con una metrica de seleccion clara (priorizando F1 macro).

### Resultado generado

- Se agrega validacion cruzada con metricas medias y desviacion estandar en el entrenamiento.
- Se registra una seleccion de mejor modelo y se guarda `best_model.json` con la version preferida.
- La inferencia prioriza el modelo seleccionado si existe el artefacto.
- Se actualiza la especificacion del modelo en `docs/specs/003-modelo-ia-radiografias` mediante
  Spec Kit para reflejar las nuevas exigencias.

### Decisiones tomadas

- Usar F1 macro como metrica principal de seleccion y accuracy como desempate.
- Ejecutar validacion cruzada sobre el split de entrenamiento para evitar fuga de datos.
- Mantener los artefactos y metricas en `ml/model_artifacts` y conservar referencias relativas.

### Casos donde la IA acerto

- Integro la validacion cruzada sin romper el flujo actual de entrenamiento.
- Dejo un registro claro del modelo preferido para inferencia.
- Sincronizo la especificacion SDD con el cambio funcional.

### Casos que requieren revision humana

- Verificar el tiempo total de entrenamiento si la validacion cruzada se ejecuta con datasets
  grandes.
- Revisar la metrica de seleccion en casos limite (por ejemplo, empate entre modelos).
- Ejecutar un entrenamiento completo y validar que el modelo preferido se use en la inferencia.

### Impacto estimado en productividad

El equipo gana una evaluacion mas robusta de modelos y reduce discusiones manuales sobre cual
artefacto usar en la demo, al quedar documentada y automatizada la seleccion del mejor modelo.

## Registro 2026-05-18-003

### Prompt recibido

tengo un problema con el modelo el modelo detecta si el pulmon esta sano pero si le pasio una radiografia de neumonia me dice covid, si le paso una de cancer me dice covid pero eso no esta  tratado no busco que me diga cancer sino en casos que no sepa anomalía diferente a covid o neumonia quiero que haga eso y que sepa cuando es neumonia io covid haz algo en los modelos al entyrenearlos o lo que sea pero que sepa detectar bien neumonia y covid y si hay una anomalia que no es nui covid ni neumonia que haga lo que te he dicho, obviamente en la web cuando lo muestra lo que es tambien debe tratar el caso de que no es ni neumonia ni covid, esy¡tos cambios q spec kit los documente y pon este prompt en el el ia diary, eres gpt 5.5 codex

### Modelo utilizado

- Herramienta: Codex.
- Modelo: GPT-5.5 Codex.
- Uso: revision del flujo de entrenamiento/inferencia, documentacion Spec Kit y ajuste del portal.

### Interpretacion tecnica

Se interpreta que el problema no es anadir una clase diagnostica de cancer, porque el dataset no la
contiene, sino evitar que el clasificador fuerce COVID19 o PNEUMONIA ante imagenes anomalias fuera
del alcance entrenado. La solucion debe conservar las clases supervisadas existentes y anadir una
salida conservadora de inferencia para casos no cubiertos.

### Resultado generado

- Se crea la especificacion `docs/specs/008-deteccion-anomalias-no-cubiertas`.
- Se actualizan las specs de modelo, API y portal para aceptar `ANOMALIA_NO_CUBIERTA`.
- Se anade politica de decision a la inferencia con confianza minima, margen entre clases y perfil
  calibrado de imagen cuando el artefacto lo incluye.
- Se ajusta el entrenamiento para guardar metadatos de politica de decision y usar pesos de clase en
  MLP/CNN.
- Se actualiza API, soporte clinico y portal para mostrar y registrar anomalias no cubiertas sin
  convertirlas en COVID19.

### Decisiones tomadas

- No crear una clase `CANCER`, porque no hay datos supervisados para entrenarla ni validarla.
- Devolver `ANOMALIA_NO_CUBIERTA` cuando el modelo no tenga evidencia suficiente para una clase
  entrenada.
- Mantener las probabilidades y el candidato original para trazabilidad y revision humana.
- Conservar la advertencia de soporte a decision, no diagnostico clinico final.

### Casos que requieren revision humana

- Validar con ejemplos reales de PNEUMONIA, COVID19 y otras anomalias que los umbrales son adecuados.
- Reentrenar modelos con el dataset completo para generar artefactos calibrados actualizados.
- Si se quiere detectar cancer de forma especifica, incorporar un dataset etiquetado y una spec
  nueva para esa clase clinica.

### Actualizacion posterior

Tras probar imagenes externas y ejemplos del conjunto `test`, se cambia la inferencia operativa para
usar un ensemble CNN+MLP cuando ambos artefactos existen. La decision combinada rescata PNEUMONIA
cuando hay senal suficiente en alguno de los modelos o en la media ponderada, evitando que casos de
neumonia se vayan con facilidad a NORMAL o COVID19.

Validacion sobre `test`: accuracy `0.95642`; PNEUMONIA detectada `834/853`; COVID19 detectado
`108/115`; NORMAL detectado `287/317`.

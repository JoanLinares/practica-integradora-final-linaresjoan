# Feature Specification: Infraestructura y Orquestacion

**Feature Branch**: `006-infra-orquestacion`

**Created**: 2026-05-12

**Status**: Draft

**Input**: User description: "Crea una especificacion de feature para la infraestructura y orquestacion (Docker + Docker Compose + Airflow). Usa contexto del repo: docker-compose.yml, Dockerfile, dags/hospital_radiography_pipeline_daily.py, README.md. Redacta en espanol, enfocandote en el QUE y POR QUE, sin detalles de implementacion. Salida en docs/specs/ con plantilla Spec Kit."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ejecucion diaria del pipeline (Priority: P1)

Como equipo de datos, necesito una ejecucion diaria programada del pipeline para asegurar que los artefactos procesados estan listos cada dia para analisis y entrenamiento.

**Why this priority**: Sin una ejecucion diaria confiable no hay datos actualizados, lo que bloquea el resto del sistema.

**Independent Test**: Se puede validar forzando una ejecucion programada y comprobando que se generan los artefactos esperados en la salida.

**Acceptance Scenarios**:

1. **Given** el entorno configurado y el dataset disponible, **When** llega la hora programada, **Then** el pipeline ejecuta todas las fases en orden y genera artefactos actualizados.
2. **Given** una fase falla durante la ejecucion, **When** ocurre el fallo, **Then** la fase se reintenta una vez y no se ejecutan fases posteriores si el fallo persiste.

---

### User Story 2 - Arranque consistente del stack (Priority: P2)

Como equipo de desarrollo u operaciones, necesito iniciar la plataforma completa o por componentes de forma consistente para trabajar en local o preparar despliegues.

**Why this priority**: Un arranque estable reduce el tiempo de puesta en marcha y evita errores de configuracion.

**Independent Test**: Se puede validar iniciando el entorno y verificando que los componentes habilitados quedan disponibles y saludables.

**Acceptance Scenarios**:

1. **Given** las variables de entorno requeridas, **When** se inicia la plataforma, **Then** los componentes habilitados quedan disponibles y reportan estado saludable.
2. **Given** se habilita solo una parte de la plataforma, **When** se inicia, **Then** solo se activan los componentes necesarios y no se generan errores por dependencias ausentes.

---

### User Story 3 - Observabilidad y diagnostico de ejecuciones (Priority: P3)

Como equipo de operaciones, necesito visibilidad del estado y los errores de cada ejecucion para diagnosticar problemas rapidamente.

**Why this priority**: La observabilidad permite reducir tiempos de respuesta y mantener la continuidad operativa.

**Independent Test**: Se puede validar ejecutando el pipeline y consultando el estado y los registros generados.

**Acceptance Scenarios**:

1. **Given** una ejecucion en curso, **When** se consulta el estado, **Then** se muestra el avance por fase con tiempos y resultados.
2. **Given** una ejecucion falla, **When** finaliza, **Then** el motivo queda registrado y el estado refleja el fallo.

---

### User Story 4 - Reentrenamiento automatizado del modelo (Priority: P2)

Como equipo de datos, quiero que tras procesar nuevas radiografias se reentrenen los modelos MLP y
CNN usados por la inferencia y la evaluacion, para que el sistema incorpore datos recientes sin
ejecutar el entrenamiento a mano.

**Why this priority**: Si entran nuevas imagenes y el modelo no se actualiza, la API puede quedarse
sirviendo una version antigua que no refleja el dataset procesado.

**Independent Test**: Se puede validar forzando una corrida del DAG y comprobando que, tras el
analisis, se generan artefactos actualizados de los modelos con metricas.

**Acceptance Scenarios**:

1. **Given** el pipeline finaliza correctamente y existe un manifest limpio, **When** continua el
   DAG, **Then** se entrenan MLP y CNN y se escriben artefactos de inferencia y metricas.
2. **Given** el entrenamiento falla, **When** ocurre el fallo, **Then** el DAG marca la tarea de
   entrenamiento como fallida y no oculta el error operativo.

---

### Edge Cases

- El dataset raiz no existe o esta vacio.
- Las credenciales de bases de datos son invalidas o no estan disponibles.
- El almacenamiento de salida esta lleno y no permite escribir artefactos.
- Ocurre un cambio horario y se evita ejecutar mas de una corrida diaria.
- Hay una ejecucion en curso cuando se dispara un nuevo intento.
- El entrenamiento falla aunque el procesado de datos haya terminado correctamente.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST proporcionar un entorno de ejecucion aislado y reproducible para la aplicacion, el pipeline y sus dependencias de datos.
- **FR-002**: El sistema MUST permitir iniciar los componentes de aplicacion, orquestacion y almacenamiento de forma conjunta o independiente segun necesidad.
- **FR-003**: El sistema MUST programar una ejecucion diaria a las 02:00 (Europe/Madrid), sin reejecuciones por dias perdidos y con un maximo de una corrida activa a la vez.
- **FR-004**: El sistema MUST ejecutar las fases de ingesta, limpieza, transformacion y analisis en orden, y exponer el estado de cada fase.
- **FR-005**: El sistema MUST reintentar una fase fallida una vez con una espera de 10 minutos y detener el flujo si el fallo persiste.
- **FR-006**: El sistema MUST permitir configurar conexiones a datos, secretos y rutas de entrada/salida mediante variables de entorno validadas al inicio.
- **FR-007**: El sistema MUST persistir logs y resultados de ejecucion para consulta posterior tras reinicios.
- **FR-008**: El sistema MUST exponer estado de salud para los componentes clave y detectar cuando no estan listos.
- **FR-009**: El sistema MUST garantizar que los artefactos procesados (manifiestos y reportes) queden accesibles para el resto del sistema al finalizar cada corrida.
- **FR-010**: El sistema MUST reentrenar los modelos MLP y CNN de radiografias despues de completar el analisis del dataset cuando el DAG se ejecute correctamente.
- **FR-011**: El reentrenamiento MUST generar artefactos de modelo, metricas y matriz de confusion para trazabilidad.
- **FR-012**: Los servicios de Airflow MUST reutilizar una unica imagen de contenedor del proyecto para evitar builds duplicados de la misma runtime.

### Key Entities *(include if feature involves data)*

- **Servicio**: Componente de la plataforma (aplicacion, orquestacion, almacenamiento) con estado y salud propios.
- **EjecucionPipeline**: Corrida programada con fecha, estado, intentos, duracion y resultados por fase.
- **FasePipeline**: Etapa del flujo (ingesta, limpieza, transformacion, analisis) con resultado individual.
- **ArtefactoProcesado**: Salidas generadas por el pipeline (manifiestos y reportes de analisis).
- **ArtefactoModelo**: Salidas generadas por el entrenamiento del modelo, incluyendo modelo, metricas y matriz de confusion.
- **ConfiguracionEntorno**: Conjunto de variables y secretos necesarios para operar el sistema.
- **RegistroOperativo**: Eventos y logs asociados a ejecuciones y estado de servicios.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Al menos 95% de las ejecuciones diarias completan con exito durante un periodo continuo de 30 dias.
- **SC-002**: Los componentes principales quedan disponibles en menos de 5 minutos tras un inicio en frio.
- **SC-003**: Un fallo de ejecucion se refleja en el estado operativo en menos de 2 minutos desde que ocurre.
- **SC-004**: Los artefactos procesados mas recientes estan disponibles en menos de 1 minuto tras finalizar el pipeline.
- **SC-005**: El equipo de operaciones identifica la causa principal de un fallo en menos de 15 minutos usando el estado y registros disponibles.

## Assumptions

- El dataset esperado esta disponible en las rutas configuradas.
- El equipo proporciona credenciales validas para los almacenes de datos requeridos.
- El horario diario a las 02:00 es aceptable para la operacion.
- La logica del pipeline y la aplicacion ya existen; esta especificacion se centra en la infraestructura y la orquestacion.

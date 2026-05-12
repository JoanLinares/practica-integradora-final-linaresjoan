# Feature Specification: Persistencia de datos del pipeline

**Feature Branch**: `[005-persistencia-datos-pipeline]`

**Created**: 2026-05-12

**Status**: Draft

**Input**: User description: "Crea una especificacion de feature para la persistencia de datos (NeonDB/PostgreSQL y MongoDB) en el pipeline. Usa contexto del repo: src/pipeline/database.py, src/database/neondb/migrations/*, README.md, docs/specs/*.md. Redacta en espanol, enfocandote en el QUE y POR QUE, sin detalles de implementacion. Salida en docs/specs/ con plantilla Spec Kit."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Persistencia estructurada del pipeline (Priority: P1)

Como responsable de datos del hospital, quiero que las salidas estructuradas del pipeline se persistan en NeonDB/PostgreSQL para habilitar auditoria, analisis y trazabilidad entre ejecuciones.

**Why this priority**: Sin estos datos persistidos no hay base confiable para reportes ni para reconstruir el estado del dataset en el tiempo.

**Independent Test**: Se puede probar ejecutando una corrida con persistencia habilitada y verificando que los datos estructurados quedan disponibles y consultables; el valor es auditable sin depender de archivos locales.

**Acceptance Scenarios**:

1. **Given** un pipeline con persistencia estructurada habilitada, **When** finaliza una ejecucion completa, **Then** las salidas estructuradas quedan guardadas y accesibles para analisis posterior.
2. **Given** un pipeline sin persistencia estructurada configurada, **When** finaliza una ejecucion completa, **Then** el pipeline termina correctamente e informa que la persistencia fue omitida.

---

### User Story 2 - Logs y salidas documentales trazables (Priority: P2)

Como operador del pipeline, quiero que los logs y salidas documentales se guarden en MongoDB para investigar fallos, revisar eventos y entender el comportamiento de cada etapa.

**Why this priority**: La trazabilidad de errores y eventos reduce tiempos de investigacion y evita repetir procesos innecesarios.

**Independent Test**: Se puede probar ejecutando una corrida y validando que los logs y documentos de salida quedan almacenados y recuperables por etapa.

**Acceptance Scenarios**:

1. **Given** MongoDB configurado para el pipeline, **When** se registran eventos durante una ejecucion, **Then** los logs se almacenan con sello temporal, etapa y nivel.

---

### User Story 3 - Comparacion entre ejecuciones (Priority: P3)

Como analista de datos, quiero consultar resumenes y metadatos de ejecuciones previas para comparar cambios en el dataset y en la calidad de los datos.

**Why this priority**: La comparacion entre ejecuciones permite detectar degradaciones de calidad y tendencias en el dataset.

**Independent Test**: Se puede probar ejecutando dos corridas y verificando que los resumenes y metadatos se pueden comparar de forma independiente.

**Acceptance Scenarios**:

1. **Given** dos ejecuciones completadas, **When** consulto sus resumenes, **Then** puedo identificar diferencias de volumen, calidad y distribucion.

---

### Edge Cases

- Que ocurre si NeonDB/PostgreSQL esta temporalmente no disponible durante la corrida?
- Que ocurre si MongoDB esta disponible al inicio pero falla durante el registro de logs?
- Como se reporta una persistencia parcial (algunas salidas guardadas y otras no)?
- Que pasa si se re-ejecuta el mismo dataset con el mismo identificador de corrida?
- Como se evita guardar rutas locales absolutas por error?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST persistir las salidas estructuradas del pipeline en NeonDB/PostgreSQL cuando la configuracion de persistencia esta disponible.
- **FR-002**: System MUST persistir logs y salidas documentales del pipeline en MongoDB cuando la configuracion de persistencia esta disponible.
- **FR-003**: System MUST excluir rutas absolutas locales de los datos compartidos; solo se permiten referencias portables a las imagenes.
- **FR-004**: System MUST permitir que el pipeline finalice aunque la persistencia no este configurada, e informar claramente la omision.
- **FR-005**: System MUST registrar metadatos de ejecucion (identificador, estado, marcas de tiempo, recuentos y errores) para auditoria.
- **FR-006**: System MUST soportar re-ejecuciones de una misma corrida de modo que los datos persistidos reflejen la version mas reciente y no existan multiples registros activos para un mismo identificador.
- **FR-007**: System MUST presentar un resumen de persistencia por destino que incluya estado y conteo de registros guardados o fallidos al finalizar la corrida.
- **FR-008**: System MUST permitir correlacionar logs y salidas documentales con la ejecucion correspondiente.

### Key Entities *(include if feature involves data)*

- **PipelineRun**: Identidad de una ejecucion con estado, marcas de tiempo, conteos y resumen de errores.
- **ManifestRecord**: Registro estructurado de una imagen con su referencia portable, etiqueta y split.
- **ImageReference**: Referencia portable de la imagen (proveedor, clave, ruta relativa, hash).
- **QualityAssessment**: Resultado de calidad asociado a una imagen (estado y hallazgos).
- **TransformationRecord**: Datos de la transformacion aplicados para entrenamiento o analisis.
- **AnalysisSummary**: Resumen agregado del dataset por clase, split y calidad.
- **LogEntry**: Evento registrado con etapa, severidad y detalle.
- **OutputDocument**: Documento de salida generado por una etapa del pipeline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Al menos el 95% de las ejecuciones programadas con persistencia configurada guardan datos estructurados y logs sin intervencion manual.
- **SC-002**: La ejecucion con persistencia habilitada completa en un tiempo no mayor al 115% del tiempo promedio de la misma corrida sin persistencia.
- **SC-003**: El 100% de los registros persistidos que referencian imagenes no contienen rutas absolutas locales.
- **SC-004**: Para cualquier ejecucion, un operador puede recuperar el resumen de la corrida y el conteo de errores en menos de 2 minutos.
- **SC-005**: Los conteos persistidos de registros estructurados coinciden exactamente con los conteos generados por el pipeline en cada corrida.

## Assumptions

- Las credenciales y accesos a NeonDB/PostgreSQL y MongoDB se proporcionan por el entorno operativo.
- El volumen de datos por corrida es coherente con el tamanio del dataset esperado en el proyecto.
- La logica de ingesta, limpieza, transformacion y analisis no cambia; este feature solo cubre la persistencia de sus salidas.
- La politica de retencion y acceso a datos persistidos se define fuera de este feature.
- La red y los servicios externos mantienen disponibilidad suficiente para la persistencia en ejecuciones normales.

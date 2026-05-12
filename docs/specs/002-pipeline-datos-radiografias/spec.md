# Feature Specification: Pipeline de datos de radiografias

**Feature Branch**: `002-pipeline-datos-radiografias`

**Created**: 2026-05-12

**Status**: Draft

**Input**: User description: "Crea una especificacion de feature para el pipeline de datos de radiografias (ingesta, limpieza/calidad, transformacion, analisis). Usa contexto del repo: src/pipeline/*.py, config/pipeline.yaml, README.md, docs/specs/*.md, ml/notebooks. Redacta en espanol, enfocandote en el QUE y POR QUE, sin detalles de implementacion. La salida debe ir en docs/specs/ con plantilla Spec Kit."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ingesta y control de calidad (Priority: P1)

El equipo de datos necesita un inventario completo y confiable de las radiografias disponibles, con validaciones de calidad que permitan detectar problemas antes de usarlas en entrenamiento o analisis.

**Why this priority**: La limpieza y el control de calidad son la base del resto del pipeline. Sin esta etapa, los resultados posteriores no son confiables.

**Independent Test**: Se puede probar con un dataset de muestra que incluya imagenes validas e invalidas, verificando que se generan los manifests de ingesta, aceptados y rechazados, con conteos consistentes.

**Acceptance Scenarios**:

1. **Given** un dataset con estructura esperada y solo imagenes validas, **When** se ejecutan ingesta y limpieza, **Then** se genera un manifest de ingesta con todos los registros y un manifest de aceptados sin rechazados.
2. **Given** un dataset con imagenes corruptas, duplicadas o con etiqueta desconocida, **When** se ejecuta la limpieza, **Then** esos registros aparecen en el manifest de rechazados con un motivo explicito y no pasan a la siguiente etapa.

---

### User Story 2 - Metadata lista para entrenamiento (Priority: P2)

El equipo de ML necesita metadata consistente y lista para entrenamiento, con referencias de almacenamiento y campos normalizados que permitan alimentar el modelo sin ajustes manuales.

**Why this priority**: La transformacion habilita el entrenamiento automatizado y evita reprocesamientos manuales.

**Independent Test**: Se puede probar usando un manifest limpio y verificando que cada registro transformado incluye los campos esperados y, si se solicita, las imagenes normalizadas quedan disponibles sin alterar los originales.

**Acceptance Scenarios**:

1. **Given** un manifest limpio, **When** se ejecuta la transformacion, **Then** cada registro incluye clase numerica, tamano objetivo, modo de color, escala de pixeles y referencia portable a la imagen.

---

### User Story 3 - Resumen analitico del dataset (Priority: P3)

El equipo de analisis necesita un informe claro sobre la distribucion de clases, particiones y tamanos para evaluar el balance del dataset y su calidad general.

**Why this priority**: El resumen analitico permite tomar decisiones sobre balanceo y calidad sin inspeccionar imagenes manualmente.

**Independent Test**: Se puede probar generando el informe sobre un dataset conocido y validando que las metricas coinciden con los conteos esperados.

**Acceptance Scenarios**:

1. **Given** un manifest transformado, **When** se ejecuta el analisis, **Then** se genera un informe con totales, distribucion por clase y split, y estadisticas de tamanos y dimensiones.

---

### Edge Cases

- Dataset raiz inexistente o sin estructura de split esperada.
- Dataset vacio sin imagenes.
- Imagenes con etiquetas fuera del catalogo esperado.
- Imagenes duplicadas o corruptas.
- Repositorios externos no configurados para guardar resultados.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST escanear el dataset configurado y generar un manifest de ingesta con identificador unico, split, etiqueta clinica y metadatos de archivo por imagen.
- **FR-002**: El sistema MUST validar integridad y metadata minima, detectando etiquetas desconocidas, imagenes corruptas, archivos vacios y duplicados.
- **FR-003**: El sistema MUST separar registros aceptados y rechazados, guardando al menos un motivo de rechazo por cada registro rechazado.
- **FR-004**: El sistema MUST generar un manifest transformado para los registros aceptados con campos normalizados (clase numerica, tamano objetivo, modo de color, escala de pixeles y referencia portable).
- **FR-005**: El sistema MUST permitir generar imagenes normalizadas cuando se solicite, sin modificar el dataset original.
- **FR-006**: El sistema MUST producir un informe de analisis con totales, distribucion por clase y split, y estadisticas de tamanos y dimensiones.
- **FR-007**: El sistema MUST persistir los artefactos de cada etapa en el area de resultados procesados, manteniendo trazabilidad entre etapas.
- **FR-008**: El sistema MUST permitir ejecutar etapas individuales o el flujo completo en una sola ejecucion.
- **FR-009**: El sistema MUST registrar eventos y salidas en repositorios estructurados y documentales cuando esten configurados, y continuar con salidas locales cuando no lo esten.
- **FR-010**: El sistema MUST evitar rutas locales absolutas en artefactos compartibles, usando referencias portables.

Criterios de aceptacion: Los escenarios de User Stories validan los requisitos anteriores mediante la inspeccion de los artefactos y sus conteos.

### Key Entities *(include if feature involves data)*

- **Registro de imagen**: Representa una radiografia individual con su etiqueta, split y metadatos basicos.
- **Manifest de ingesta**: Inventario completo de imagenes y su metadata observable.
- **Registro de calidad**: Resultado de validaciones con estado y motivos de rechazo.
- **Manifest transformado**: Metadata normalizada lista para entrenamiento y analisis.
- **Informe de analisis**: Resumen agregado del dataset para consumo humano.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Para un dataset con $N$ imagenes en la estructura esperada, el manifest de ingesta contiene exactamente $N$ registros.
- **SC-002**: El 100% de los registros rechazados incluye al menos un motivo de rechazo.
- **SC-003**: El 100% de los registros aceptados aparece en el manifest transformado con todos los campos normalizados requeridos.
- **SC-004**: El informe de analisis incluye totales, distribucion por clase y split, y estadisticas de tamanos y dimensiones consistentes con el manifest transformado.

## Assumptions

- El dataset se organiza por splits (train/test) y por tres clases clinicas esperadas.
- El equipo cuenta con acceso de lectura al dataset y escritura al area de resultados procesados.
- Los repositorios externos para salidas estructuradas o documentales pueden no estar disponibles y el pipeline debe seguir operando localmente.
- El pipeline prepara datos para soporte a decision, no emite diagnosticos clinicos.

# Feature Specification: Modelo IA radiografias

**Feature Branch**: `003-modelo-ia-radiografias`

**Created**: 2026-05-12

**Status**: Draft

**Input**: User description: "Crea una especificacion de feature para el modelo de IA de clasificacion de radiografias (entrenamiento, artefactos, inferencia como soporte a decision). Usa contexto del repo: ml/models/*.py, ml/model_artifacts, README.md, docs/specs/*.md. Redacta en espanol, enfocandote en el QUE y POR QUE, sin detalles de implementacion. Salida en docs/specs/ con plantilla Spec Kit."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Consulta de prediccion clinica (Priority: P1)

Un profesional clinico solicita la clasificacion de una radiografia de torax para recibir un apoyo a la decision y revisar el nivel de confianza antes de emitir su criterio.

**Why this priority**: Es el flujo principal que entrega valor inmediato al area clinica al reducir incertidumbre y acelerar el triage.

**Independent Test**: Puede probarse enviando una radiografia valida y verificando que el sistema devuelve clase, confianza y un aviso de soporte a decision.

**Acceptance Scenarios**:

1. **Given** una radiografia valida y accesible, **When** el usuario solicita la prediccion, **Then** recibe la clase estimada y su confianza asociada.
2. **Given** una radiografia valida, **When** se devuelve el resultado, **Then** el sistema muestra un aviso que indica que la prediccion es solo soporte a decision.

---

### User Story 2 - Entrenamiento y versionado del modelo (Priority: P2)

Un responsable de datos entrena un nuevo modelo a partir de un inventario curado de radiografias para mejorar la calidad del soporte a decision y dejar disponibles los artefactos de la nueva version.

**Why this priority**: Mantener el modelo actualizado es clave para sostener la confianza y la eficacia del soporte clinico.

**Independent Test**: Puede probarse ejecutando un entrenamiento con un inventario valido y verificando que se generan todos los artefactos y metricas requeridas.

**Acceptance Scenarios**:

1. **Given** un inventario de radiografias con particiones de entrenamiento y prueba, **When** se ejecuta el entrenamiento, **Then** se genera un conjunto completo de artefactos del modelo.

---

### User Story 3 - Revision de calidad y auditoria (Priority: P3)

Un responsable de calidad revisa la ficha tecnica y las metricas de la version entrenada para decidir si es apta para uso en soporte a decision.

**Why this priority**: La aprobacion interna reduce riesgos clinicos y asegura transparencia sobre el desempeno del modelo.

**Independent Test**: Puede probarse revisando que la documentacion del modelo incluya metricas, limitaciones y fecha de entrenamiento.

**Acceptance Scenarios**:

1. **Given** una version del modelo entrenada, **When** el revisor consulta la ficha tecnica, **Then** encuentra las metricas, el alcance de uso y las limitaciones.

---

### User Story 4 - Evidencia de redes neuronales y accuracy (Priority: P2)

Un responsable academico revisa un notebook de investigacion del modelo para comprobar que el equipo
ha evaluado arquitecturas de redes neuronales adecuadas para imagenes, ha medido accuracy y ha
comparado el comportamiento por clase.

**Why this priority**: El enunciado pide documentar la eleccion del modelo, el tratamiento de datos
y la integracion con el resto de la infraestructura. En radiografias, una CNN es la arquitectura
natural a justificar, y el MLP se mantiene como comparativa neuronal ligera y fallback operativo.

**Independent Test**: Puede probarse abriendo el notebook de modelo y verificando que incluye
carga del dataset, preprocesado, entrenamiento/evaluacion, curvas y matriz de confusion.

**Acceptance Scenarios**:

1. **Given** el dataset de radiografias disponible, **When** se ejecuta el notebook del modelo,
   **Then** se calcula accuracy de test y se muestran metricas por clase.
2. **Given** una matriz de confusion, **When** se revisan los errores, **Then** se identifica si el
   modelo confunde sistematicamente PNEUMONIA y COVID19.

---

### Edge Cases

- Que ocurre si la radiografia no existe o es inaccesible?
- Como responde el sistema si el inventario no incluye particiones de entrenamiento y prueba?
- Que pasa cuando la imagen esta corrupta o en un formato no soportado?
- Como se reporta un resultado sin probabilidades disponibles?
- Como se comunica un resultado de imagen cuando el contexto clinico del formulario sugiere mayor
  prioridad de revision?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST permitir entrenar modelos MLP y CNN usando un inventario de radiografias etiquetadas con particiones de entrenamiento y prueba.
- **FR-002**: El sistema MUST aceptar unicamente las clases clinicas definidas: NORMAL, PNEUMONIA y COVID19.
- **FR-003**: El entrenamiento MUST generar artefactos que incluyan el modelo entrenado, metricas globales y por clase, matriz de confusion y ficha tecnica.
- **FR-003a**: La investigacion del modelo MUST documentar una arquitectura CNN para imagenes y una comparativa MLP, justificando su relacion con el problema.
- **FR-004**: Cada ejecucion de entrenamiento MUST registrar fecha, volumen de datos y la version del modelo resultante para trazabilidad.
- **FR-005**: El sistema MUST ofrecer inferencia para una radiografia individual y devolver clase predicha y nivel de confianza; debe incluir probabilidades por clase cuando esten disponibles.
- **FR-005a**: Cuando exista contexto clinico del formulario, el sistema MUST tratarlo como apoyo para priorizacion e interpretacion, sin sustituir la clase predicha por la imagen.
- **FR-006**: Los resultados de inferencia MUST incluir un aviso explicito de que el modelo es soporte a decision y no un diagnostico final.
- **FR-007**: El sistema MUST permitir asociar cada prediccion con la version del modelo que la genero.
- **FR-008**: El sistema MUST manejar entradas invalidas con mensajes claros sin interrumpir el servicio de soporte.
- **FR-009**: El entrenamiento MUST preservar el dataset original sin modificar las imagenes fuente.
- **FR-010**: El sistema MUST permitir comparar versiones y arquitecturas del modelo usando el mismo conjunto de metricas basicas.

### Key Entities *(include if feature involves data)*

- **Radiografia**: Imagen clinica de torax con etiqueta de clase y metadatos de origen.
- **Prediccion**: Resultado de inferencia con clase estimada, confianza y referencia a version de modelo.
- **Ejecucion de entrenamiento**: Evento que produce una version del modelo con sus metricas.
- **Artefacto de modelo**: Conjunto de archivos que representan el modelo entrenado y su documentacion.
- **Reporte de metricas**: Resumen cuantitativo del desempeno global y por clase.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100% de los entrenamientos exitosos producen el conjunto completo de artefactos definidos.
- **SC-002**: El 95% de las solicitudes de inferencia entregan resultado en 5 segundos o menos bajo condiciones operativas normales.
- **SC-003**: El 100% de las predicciones incluye clase y referencia de version; el 100% incluye confianza cuando esta disponible.
- **SC-004**: Al menos el 90% de usuarios clinicos en pruebas internas completa la consulta de prediccion sin asistencia en el primer intento.

## Assumptions

- Se dispone de un inventario curado de radiografias etiquetadas y particionadas en entrenamiento y prueba.
- Las radiografias son accesibles desde el entorno del sistema hospitalario.
- El uso del modelo se limita a soporte a decision clinica y no sustituye diagnostico profesional.
- Las versiones del modelo pasan por una revision de calidad antes de su uso operativo.
- El entrenamiento se puede ejecutar bajo demanda y tambien de forma automatizada por Airflow tras validar el dataset procesado.

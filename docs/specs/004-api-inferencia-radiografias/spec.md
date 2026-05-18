# Feature Specification: API e inferencia de radiografias

**Feature Branch**: `004-api-inferencia-radiografias`

**Created**: 2026-05-12

**Status**: Draft

**Input**: User description: "Crea una especificacion de feature para la API e inferencia de radiografias (endpoints de salud e inferencia). Usa contexto del repo: app.py, src/services/radiography_inference_service.py, README.md. Redacta en espanol, enfocandote en el QUE y POR QUE, sin detalles de implementacion. Salida en docs/specs/ con plantilla Spec Kit."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Solicitar inferencia de radiografia (Priority: P1)

Como integrador clinico, quiero solicitar la inferencia de una radiografia de torax mediante una referencia de imagen para recibir una clasificacion clinicamente util y apoyar el triaje.

**Why this priority**: La inferencia es el valor principal del sistema y habilita el uso clinico inmediato.

**Independent Test**: Se puede probar enviando una referencia valida y verificando que se recibe una clasificacion con estado finalizado.

**Acceptance Scenarios**:

1. **Given** una referencia valida a una radiografia de torax, **When** se solicita la inferencia, **Then** se devuelve una clasificacion entre NORMAL, PNEUMONIA y COVID19 o una salida `ANOMALIA_NO_CUBIERTA` con sus puntuaciones y un estado completado.
2. **Given** que falta la referencia de imagen, **When** se solicita la inferencia, **Then** se devuelve un error claro que indica el dato faltante y no se procesa la solicitud.

---

### User Story 1.1 - Subir una imagen para inferencia (Priority: P1)

Como operador clinico, quiero subir una imagen de radiografia directamente para recibir la clasificacion sin depender de rutas locales, de modo que el flujo sea usable desde el portal web.

**Why this priority**: El portal web requiere una via simple para ejecutar inferencias sin exponer rutas locales.

**Independent Test**: Se puede probar subiendo una imagen valida y verificando que la API devuelve la clasificacion.

**Acceptance Scenarios**:

1. **Given** una imagen valida, **When** se sube a la API, **Then** se devuelve una clasificacion con sus probabilidades.
2. **Given** una imagen invalida o vacia, **When** se intenta subir, **Then** se devuelve un error claro y no se procesa la solicitud.

---

### User Story 2 - Verificar salud del servicio (Priority: P2)

Como operador de TI, quiero consultar endpoints de salud para conocer el estado general del servicio y el estado de sus dependencias criticas, de modo que pueda actuar ante degradaciones.

**Why this priority**: La operacion segura requiere visibilidad del estado de la API y sus dependencias para evitar incidentes.

**Independent Test**: Se puede probar invocando el endpoint de salud general y verificando el detalle por dependencia.

**Acceptance Scenarios**:

1. **Given** que el servicio y sus dependencias estan disponibles, **When** se consulta el endpoint de salud general, **Then** se reporta estado saludable con el detalle por dependencia.
2. **Given** que una dependencia critica no esta disponible, **When** se consulta el endpoint de salud, **Then** se reporta estado degradado indicando la dependencia afectada.

---

### User Story 3 - Consultar informacion de la API (Priority: P3)

Como integrador, quiero consultar un endpoint de informacion para conocer version, endpoints disponibles y clases soportadas, de forma que pueda integrar sin ambiguedades.

**Why this priority**: Facilita la integracion rapida y reduce dependencias de documentacion externa.

**Independent Test**: Se puede probar consultando el endpoint de informacion y validando que incluye version, endpoints y clases.

**Acceptance Scenarios**:

1. **Given** el servicio en ejecucion, **When** se consulta el endpoint de informacion, **Then** se devuelve la version del servicio, endpoints disponibles y clases soportadas.

---

### User Story 4 - Inferencia con contexto clinico opcional (Priority: P2)

Como operador clinico, quiero enviar junto a la radiografia datos del formulario del paciente para
que el sistema priorice la revision y explique factores de contexto, manteniendo separada la
prediccion de imagen del juicio clinico final.

**Why this priority**: El formulario contiene edad, riesgo y condiciones que ayudan al triaje, pero
no deben forzar una clase radiologica sin evidencia de imagen.

**Independent Test**: Se puede probar enviando una imagen con contexto de alto riesgo y verificando
que la respuesta incluye prioridad clinica y advertencia de soporte a decision.

**Acceptance Scenarios**:

1. **Given** una radiografia y contexto clinico de alto riesgo, **When** se solicita la inferencia,
   **Then** se devuelve la clase de imagen y una prioridad clinica ajustada por el formulario.
2. **Given** probabilidades cercanas entre PNEUMONIA y COVID19, **When** se devuelve la respuesta,
   **Then** el sistema indica que debe revisarse el diferencial clinico.

---

### Edge Cases

- Que ocurre si la referencia apunta a una imagen inexistente o inaccesible?
- Como se responde cuando la imagen no corresponde a una radiografia de torax valida?
- Que ocurre si los artefactos de inferencia no estan disponibles temporalmente?
- Como se reporta la salud cuando hay una degradacion parcial en dependencias de datos?
- Como se evita que el contexto del formulario sobrescriba la prediccion de imagen como si fuese un
  diagnostico final?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema DEBE exponer un endpoint de salud general del servicio.
- **FR-002**: El sistema DEBE exponer endpoints de salud por dependencia critica y reportar su estado individual.
- **FR-003**: El sistema DEBE aceptar solicitudes de inferencia con una referencia de imagen de radiografia de torax.
- **FR-004**: El sistema DEBE devolver la clasificacion entre NORMAL, PNEUMONIA y COVID19, o `ANOMALIA_NO_CUBIERTA` cuando no haya evidencia suficiente para una clase entrenada, con puntuaciones asociadas y un estado de procesamiento.
- **FR-005**: El sistema DEBE responder con errores claros y accionables cuando falten datos requeridos o la referencia sea invalida.
- **FR-006**: El sistema DEBE indicar indisponibilidad temporal cuando la inferencia no pueda ejecutarse por falta de artefactos.
- **FR-007**: El sistema DEBE exponer un endpoint de informacion con version, endpoints disponibles y clases soportadas.
- **FR-008**: El sistema DEBE entregar respuestas en un formato estructurado y consistente para salud, informacion e inferencia.
- **FR-009**: El sistema DEBE aceptar carga directa de imagenes para inferencia cuando el flujo clinico lo requiera.
- **FR-010**: El sistema DEBE aceptar contexto clinico opcional del formulario para devolver una prioridad de revision y factores explicativos separados de la prediccion de imagen.
- **FR-011**: El sistema DEBE mantener la advertencia de soporte a decision cuando combine imagen y contexto clinico.

### Key Entities *(include if feature involves data)*

- **Solicitud de inferencia**: Representa la peticion de clasificacion con referencia de imagen y metadatos minimos.
- **Resultado de inferencia**: Representa la clase predicha, sus puntuaciones y el estado de la solicitud.
- **Estado de salud**: Representa el estado general del servicio y el detalle de dependencias criticas.
- **Informacion del servicio**: Representa version, endpoints expuestos y clases soportadas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Al menos 95% de las solicitudes de inferencia con referencia valida se completan en menos de 10 segundos.
- **SC-002**: El 99% de las consultas de salud responden en menos de 1 segundo durante operacion normal.
- **SC-003**: El 98% de las solicitudes de inferencia devuelve una clasificacion valida o un error claro y accionable.
- **SC-004**: El 90% de los integradores puede completar una integracion basica (salud e inferencia) en menos de 1 hora.

## Assumptions

- El control de acceso se apoya en los mecanismos existentes del entorno hospitalario.
- Las referencias de imagen apuntan a radiografias accesibles para el servicio.
- Los artefactos de inferencia ya estan entrenados y disponibles en el entorno.
- La API acepta referencias de imagen y carga directa cuando el canal de uso lo requiere.

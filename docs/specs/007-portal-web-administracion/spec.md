# Feature Specification: Portal web de administracion e inferencia clinica

**Feature Branch**: `007-portal-web-administracion`

**Created**: 2026-05-12

**Status**: Draft

**Input**: User description: "Crear una web para administracion de usuarios con sus enfermedades, carga de imagenes y deteccion de enfermedad con el modelo."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Administrar pacientes (Priority: P1)

Como personal clinico, quiero registrar y actualizar pacientes con sus enfermedades y riesgos, para mantener trazabilidad en las evaluaciones y organizar la operacion diaria.

**Why this priority**: La administracion de pacientes es necesaria para que el equipo tenga contexto clinico al interpretar las inferencias.

**Independent Test**: Se puede probar creando, editando y eliminando pacientes desde el portal y verificando que los cambios se reflejan en la tabla.

**Acceptance Scenarios**:

1. **Given** un formulario completo, **When** se registra un paciente, **Then** aparece en la lista con su diagnostico y nivel de riesgo.
2. **Given** un paciente existente, **When** se actualiza su informacion clinica, **Then** se muestra la informacion actualizada en el listado.
3. **Given** un paciente seleccionado, **When** se elimina, **Then** el paciente deja de aparecer en el listado.

---

### User Story 2 - Ejecutar inferencia con una radiografia (Priority: P1)

Como operador clinico, quiero cargar una radiografia y recibir la clasificacion del modelo (NORMAL, PNEUMONIA, COVID19), para apoyar el triaje sin reemplazar el diagnostico medico.

**Why this priority**: La inferencia es el valor principal del sistema y habilita el flujo de soporte clinico.

**Independent Test**: Se puede probar cargando una imagen valida y verificando que se devuelve una clase y sus probabilidades.

**Acceptance Scenarios**:

1. **Given** una imagen valida, **When** se ejecuta la inferencia, **Then** el sistema devuelve una clasificacion y sus probabilidades.
2. **Given** una imagen asociada a un paciente, **When** se ejecuta la inferencia, **Then** el historial registra el resultado con referencia al paciente.
3. **Given** una imagen invalida o ausente, **When** se ejecuta la inferencia, **Then** el sistema devuelve un error claro y no procesa la solicitud.

---

### User Story 3 - Revisar seguimiento y salud del sistema (Priority: P2)

Como responsable operativo, quiero revisar el estado del sistema y el historial reciente, para detectar fallos y asegurar continuidad del servicio.

**Why this priority**: La operacion requiere visibilidad del estado y la trazabilidad de las ejecuciones.

**Independent Test**: Se puede probar consultando el panel de estado y el historial tras ejecutar una inferencia.

**Acceptance Scenarios**:

1. **Given** el servicio en ejecucion, **When** se consulta el panel, **Then** se muestra el estado de dependencias y el historial reciente.

---

### Edge Cases

- Que ocurre si el archivo supera el limite de tamano o no es una imagen valida?
- Que ocurre si el modelo entrenado no esta disponible?
- Como se reporta una inferencia sin paciente asociado?
- Que ocurre si hay conflictos al guardar datos de administracion?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El portal DEBE mostrar un panel con secciones de administracion, inferencia y seguimiento.
- **FR-002**: El sistema DEBE permitir crear, actualizar y eliminar pacientes con diagnosticos y riesgos clinicos.
- **FR-003**: El sistema DEBE aceptar la carga de radiografias para ejecutar inferencias con el modelo entrenado.
- **FR-004**: El sistema DEBE devolver una clasificacion entre NORMAL, PNEUMONIA y COVID19 con probabilidades asociadas.
- **FR-005**: El sistema DEBE registrar un historial de inferencias con referencia al paciente cuando aplique.
- **FR-006**: El portal DEBE mostrar el estado de salud del servicio y sus dependencias criticas.
- **FR-007**: El portal DEBE incluir advertencias claras de soporte a decision y limitaciones clinicas.
- **FR-008**: El sistema DEBE manejar errores de carga y validacion con mensajes accionables.

### Key Entities *(include if feature involves data)*

- **Paciente**: Persona registrada con informacion clinica, diagnosticos y riesgo.
- **Inferencia**: Resultado de la prediccion con clase, probabilidades y metadatos.
- **Imagen**: Archivo de radiografia cargado para analisis.
- **Estado del sistema**: Indicadores de disponibilidad de dependencias criticas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 95% de las inferencias cargadas se completan en menos de 10 segundos.
- **SC-002**: El 99% de las consultas de estado responden en menos de 1 segundo.
- **SC-003**: El 90% de los usuarios puede completar un flujo de administracion y una inferencia sin ayuda externa.
- **SC-004**: El historial de inferencias se actualiza en menos de 2 segundos despues de cada ejecucion.

## Assumptions

- El modelo entrenado y sus artefactos ya existen en el entorno.
- Las imagenes cargadas corresponden a radiografias de torax compatibles.
- El portal se usa como soporte a decision, no como diagnostico final.
- Las referencias de imagen almacenadas deben ser portables y no absolutas.

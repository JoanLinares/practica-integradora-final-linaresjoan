# Feature Specification: Portal web de administracion e inferencia clinica

**Feature Branch**: `007-portal-web-administracion`

**Created**: 2026-05-12

**Status**: Draft

**Input**: User description: "Crear una web para administracion de usuarios con sus enfermedades, carga de imagenes y deteccion de enfermedad con el modelo. Reestructurar el portal para que la radiografia se cargue desde el formulario de paciente, eliminar pacientes hardcodeados y persistir pacientes en NeonDB."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Administrar pacientes (Priority: P1)

Como personal clinico, quiero registrar y actualizar pacientes con sus datos administrativos, condiciones, riesgos y una radiografia opcional en el mismo formulario, para mantener trazabilidad en NeonDB sin introducir manualmente la sospecha que debe generar el modelo.

**Why this priority**: La administracion de pacientes es necesaria para que el equipo tenga contexto clinico al interpretar las inferencias.

**Independent Test**: Se puede probar creando, editando y eliminando pacientes desde el portal y verificando que los cambios se reflejan en la tabla.

**Acceptance Scenarios**:

1. **Given** un formulario completo sin radiografia, **When** se registra un paciente, **Then** aparece en la lista persistido en NeonDB y sin sospecha IA hasta que se ejecute una inferencia asociada.
2. **Given** un paciente existente, **When** se actualiza su informacion clinica, **Then** se muestra la informacion actualizada en el listado sin sobrescribir la sospecha IA generada por el modelo.
3. **Given** un formulario de paciente con radiografia valida, **When** se guarda, **Then** se registra o actualiza el paciente y se ejecuta la inferencia asociada a ese paciente.
4. **Given** un paciente seleccionado, **When** se elimina, **Then** el paciente deja de aparecer en el listado.

---

### User Story 2 - Ejecutar inferencia con una radiografia (Priority: P1)

Como operador clinico, quiero que la radiografia del paciente se analice con el modelo (NORMAL, PNEUMONIA, COVID19 o anomalia no cubierta) y que los datos del formulario modulen la prioridad de revision, para apoyar el triaje sin reemplazar el diagnostico medico.

**Why this priority**: La inferencia es el valor principal del sistema y habilita el flujo de soporte clinico.

**Independent Test**: Se puede probar guardando un paciente con una imagen valida y verificando que se devuelve una clase, sus probabilidades y la sospecha queda asociada al paciente.

**Acceptance Scenarios**:

1. **Given** una imagen valida en el formulario de paciente, **When** se guarda el formulario, **Then** el sistema devuelve una clasificacion y sus probabilidades.
2. **Given** una imagen asociada a un paciente, **When** se ejecuta la inferencia, **Then** el historial registra el resultado con referencia al paciente y el paciente queda actualizado con la sospecha detectada por el modelo y la prioridad clinica de soporte.
3. **Given** una imagen invalida o ausente, **When** se ejecuta la inferencia, **Then** el sistema devuelve un error claro y no procesa la solicitud.
4. **Given** un paciente con edad, riesgo o condiciones relevantes, **When** se ejecuta la inferencia, **Then** el portal muestra factores del formulario que influyen en la prioridad, sin cambiar de forma opaca la clase de imagen.

---

### User Story 3 - Revisar seguimiento y salud del sistema (Priority: P2)

Como responsable operativo, quiero revisar el estado del sistema y el historial reciente de inferencias, para detectar fallos y asegurar continuidad del servicio.

**Why this priority**: La operacion requiere visibilidad del estado y la trazabilidad de las ejecuciones.

**Independent Test**: Se puede probar consultando el panel de estado y el historial tras ejecutar una inferencia.

**Acceptance Scenarios**:

1. **Given** el servicio en ejecucion, **When** se consulta el panel, **Then** se muestra el estado de dependencias y el historial reciente.

---

### Edge Cases

- Que ocurre si el archivo supera el limite de tamano o no es una imagen valida?
- Que ocurre si el modelo entrenado no esta disponible?
- Que ocurre si NeonDB no esta configurada o no responde?
- Como se evita guardar pacientes de demostracion o hardcodeados?
- Que ocurre si hay conflictos al guardar datos de administracion?
- Como se muestra una radiografia anomala con probabilidades cercanas entre PNEUMONIA y COVID19 sin afirmar un diagnostico final?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El portal DEBE mostrar un panel de administracion de pacientes con carga opcional de radiografia y un panel de seguimiento del historial de inferencias.
- **FR-002**: El sistema DEBE permitir crear, actualizar y eliminar pacientes con datos administrativos, condiciones y riesgos clinicos, sin solicitar diagnostico o sospecha IA en el alta.
- **FR-003**: El sistema DEBE aceptar la carga de radiografias desde el formulario de paciente para ejecutar inferencias con el modelo entrenado.
- **FR-004**: El sistema DEBE devolver una clasificacion entre NORMAL, PNEUMONIA y COVID19, o `ANOMALIA_NO_CUBIERTA` cuando corresponda, con probabilidades asociadas.
- **FR-005**: El sistema DEBE registrar un historial de inferencias con referencia al paciente cuando aplique y actualizar la sospecha IA del paciente con la clasificacion detectada por el modelo.
- **FR-005a**: El sistema DEBE registrar la prioridad clinica de soporte derivada de la combinacion entre prediccion de imagen y datos del formulario.
- **FR-006**: El portal DEBE mostrar el estado de salud del servicio y sus dependencias criticas.
- **FR-007**: El portal DEBE incluir advertencias claras de soporte a decision y limitaciones clinicas.
- **FR-008**: El sistema DEBE manejar errores de carga y validacion con mensajes accionables.
- **FR-009**: El sistema DEBE persistir pacientes e inferencias del portal en NeonDB/PostgreSQL y no debe inicializar pacientes hardcodeados.

### Key Entities *(include if feature involves data)*

- **Paciente**: Persona registrada con informacion administrativa, condiciones, riesgo clinico y sospecha IA derivada de la ultima inferencia asociada.
- **Inferencia**: Resultado de la prediccion con clase, probabilidades, prioridad clinica de soporte y metadatos.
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
- El portal no debe crear pacientes de demostracion por defecto en entornos de uso real.
- NeonDB/PostgreSQL es el origen de verdad para pacientes e historial de inferencias del portal.

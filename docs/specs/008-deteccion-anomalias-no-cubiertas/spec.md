# Feature Specification: Deteccion de anomalias no cubiertas

**Feature Branch**: `008-deteccion-anomalias-no-cubiertas`

**Created**: 2026-05-18

**Status**: Draft

**Input**: User description: "tengo un problema con el modelo el modelo detecta si el pulmon esta sano pero si le pasio una radiografia de neumonia me dice covid, si le paso una de cancer me dice covid pero eso no esta tratado no busco que me diga cancer sino en casos que no sepa anomalia diferente a covid o neumonia quiero que haga eso y que sepa cuando es neumonia io covid haz algo en los modelos al entyrenearlos o lo que sea pero que sepa detectar bien neumonia y covid y si hay una anomalia que no es nui covid ni neumonia que haga lo que te he dicho, obviamente en la web cuando lo muestra lo que es tambien debe tratar el caso de que no es ni neumonia ni covid, esy¡tos cambios q spec kit los documente y pon este prompt en el el ia diary, eres gpt 5.5 codex"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - No forzar COVID19 ante anomalias fuera de alcance (Priority: P1)

Como operador clinico, quiero que una radiografia con una alteracion que no encaja de forma fiable
con COVID19 ni PNEUMONIA se marque como anomalia no cubierta, para no inducir una sospecha concreta
que el modelo no puede justificar.

**Why this priority**: El principal riesgo actual es que el sistema convierta patologias no
entrenadas en COVID19 por obligar al clasificador a elegir entre tres clases.

**Independent Test**: Puede probarse ejecutando inferencia sobre una imagen anomala o de baja
evidencia y verificando que la respuesta muestra una salida fuera de alcance, no COVID19 por defecto.

**Acceptance Scenarios**:

1. **Given** una radiografia anomala fuera de las clases entrenadas, **When** el modelo no tiene
   evidencia suficiente para COVID19 o PNEUMONIA, **Then** devuelve `ANOMALIA_NO_CUBIERTA`.
2. **Given** una radiografia fuera de alcance, **When** se muestra el resultado, **Then** el sistema
   conserva las puntuaciones candidatas y avisa que no diagnostica la causa de la anomalia.
3. **Given** una salida fuera de alcance, **When** se guarda el historial, **Then** queda registrada
   como resultado distinto de COVID19 y PNEUMONIA.

---

### User Story 2 - Mantener distincion entre PNEUMONIA y COVID19 (Priority: P1)

Como responsable de datos, quiero que el entrenamiento y la inferencia sean mas conservadores al
separar PNEUMONIA y COVID19, para reducir falsas sospechas cuando las probabilidades son cercanas o
la confianza no es suficiente.

**Why this priority**: La confusion entre PNEUMONIA y COVID19 afecta directamente a la utilidad del
soporte a decision.

**Independent Test**: Puede probarse con radiografias de test de PNEUMONIA y COVID19 y revisando
que solo se emite una clase concreta cuando la evidencia supera umbrales definidos.

**Acceptance Scenarios**:

1. **Given** una radiografia de PNEUMONIA con evidencia suficiente, **When** se ejecuta inferencia,
   **Then** el resultado sigue siendo `PNEUMONIA`.
2. **Given** una radiografia de COVID19 con evidencia suficiente, **When** se ejecuta inferencia,
   **Then** el resultado sigue siendo `COVID19`.
3. **Given** probabilidades cercanas entre PNEUMONIA y COVID19, **When** la separacion no es clara,
   **Then** el sistema prioriza una salida conservadora o una nota de revision diferencial.

---

### User Story 3 - Mostrar el caso fuera de alcance en API y portal (Priority: P2)

Como usuario del portal, quiero ver claramente que el resultado no corresponde a NORMAL, PNEUMONIA
ni COVID19 cuando el modelo lo detecta como fuera de alcance, para interpretar correctamente el
soporte clinico.

**Why this priority**: La salida debe ser comprensible en la web y en el historial, no solo en el
codigo del modelo.

**Independent Test**: Puede probarse forzando una inferencia fuera de alcance y verificando que API,
portal e historial muestran el texto especifico y la advertencia clinica.

**Acceptance Scenarios**:

1. **Given** una inferencia `ANOMALIA_NO_CUBIERTA`, **When** la API responde, **Then** incluye una
   explicacion, candidato conocido si existe, puntuaciones por clase y aviso de soporte a decision.
2. **Given** una inferencia `ANOMALIA_NO_CUBIERTA`, **When** se renderiza el portal, **Then** muestra
   "Anomalia no cubierta" y no la etiqueta cruda como si fuera un diagnostico final.
3. **Given** el historial de inferencias, **When** aparece una anomalia no cubierta, **Then** queda
   diferenciada de COVID19 y PNEUMONIA.

## Edge Cases

- Que ocurre si una imagen normal tiene baja confianza por calidad deficiente?
- Como se comunica que el sistema no diagnostica cancer u otras patologias no entrenadas?
- Como se evita ocultar una posible PNEUMONIA/COVID19 real por umbrales demasiado estrictos?
- Que ocurre si el artefacto entrenado no contiene metadatos de calibracion?
- Como se conserva la trazabilidad del candidato original del modelo cuando se emite una salida
  fuera de alcance?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST mantener las clases entrenadas `NORMAL`, `PNEUMONIA` y `COVID19`.
- **FR-002**: El sistema MUST permitir una salida de inferencia adicional `ANOMALIA_NO_CUBIERTA`
  cuando la imagen no tenga evidencia suficiente para una clase patologica entrenada.
- **FR-003**: La salida `ANOMALIA_NO_CUBIERTA` MUST indicar que no identifica la causa concreta de
  la anomalia y que requiere revision clinica humana.
- **FR-004**: El entrenamiento MUST generar metadatos de politica de decision para apoyar umbrales
  de confianza, margen entre clases y deteccion conservadora fuera de alcance cuando sea posible.
- **FR-005**: La inferencia MUST conservar el candidato original del modelo, su confianza y las
  probabilidades por clase cuando cambie la salida final a `ANOMALIA_NO_CUBIERTA`.
- **FR-006**: El portal web MUST mostrar una etiqueta legible para `ANOMALIA_NO_CUBIERTA` y una nota
  de fuera de alcance.
- **FR-007**: El historial de inferencias MUST persistir la salida final sin convertir anomalias no
  cubiertas en COVID19 ni PNEUMONIA.
- **FR-008**: El sistema MUST mantener la advertencia de soporte a decision y no diagnostico clinico
  final en todos los resultados.
- **FR-009**: Si un artefacto antiguo no contiene calibracion, la inferencia MUST aplicar una
  politica conservadora por defecto.
- **FR-010**: Cuando existan modelos CNN y MLP entrenados, la inferencia SHOULD combinar sus
  puntuaciones para reducir errores de PNEUMONIA frente a NORMAL/COVID19.
- **FR-011**: La decision final SHOULD priorizar PNEUMONIA cuando exista senal consistente de
  neumonia en el ensemble, salvo evidencia claramente dominante de NORMAL o COVID19.

### Key Entities *(include if feature involves data)*

- **Clase entrenada**: Una de las etiquetas aprendidas por el modelo supervisado.
- **Anomalia no cubierta**: Salida conservadora para una imagen que no puede asignarse con
  suficiente evidencia a NORMAL, PNEUMONIA o COVID19.
- **Candidato del modelo**: Clase original con mayor puntuacion antes de aplicar la politica de
  decision.
- **Politica de decision**: Metadatos de umbrales y razones usados para aceptar o rechazar una clase
  concreta.
- **Resultado final de inferencia**: Salida mostrada y persistida tras aplicar la politica de
  decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100% de las inferencias fuera de alcance devuelven una etiqueta distinta de
  COVID19/PNEUMONIA cuando la politica de decision rechaza el candidato.
- **SC-002**: El 100% de las respuestas fuera de alcance incluyen candidato original, puntuaciones
  por clase y advertencia clinica.
- **SC-003**: El portal muestra una etiqueta legible y diferenciada para `ANOMALIA_NO_CUBIERTA`.
- **SC-004**: El entrenamiento exitoso deja documentada la politica de decision en los artefactos de
  metricas o en el bundle del modelo.
- **SC-005**: La inferencia combinada mejora la deteccion de PNEUMONIA respecto a usar solo el
  modelo CNN o solo el MLP en el conjunto de prueba disponible.

## Assumptions

- El dataset actual no contiene una clase supervisada de cancer u otras patologias distintas de
  PNEUMONIA/COVID19.
- La salida fuera de alcance no diagnostica la patologia desconocida; solo evita forzar una etiqueta
  entrenada cuando no hay evidencia suficiente.
- La revision clinica humana sigue siendo obligatoria antes de cualquier decision sanitaria.

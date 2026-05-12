# Codex Instructions

## Spec Kit y SDD

- `docs/specs/` es la ubicacion canonica de Spec Kit y de cualquier documentacion SDD del proyecto.
- No crear carpetas nuevas de especificaciones en `specs/` en la raiz del repositorio.
- Para nuevas features, crear siempre:
  - `docs/specs/[###-feature-name]/spec.md`
  - `docs/specs/[###-feature-name]/checklists/requirements.md`
  - `docs/specs/[###-feature-name]/plan.md`, `tasks.md`, `research.md`, `data-model.md`, `quickstart.md` o `contracts/` solo si el flujo de Spec Kit los pide.
- Si se ejecutan flujos de Spec Kit, usar `SPECIFY_FEATURE_DIRECTORY=docs/specs/[###-feature-name]` cuando haga falta fijar la ruta explicitamente.
- Antes de implementar cambios funcionales, revisar la spec relacionada en `docs/specs/` y mantener la trazabilidad entre requisitos, codigo y documentacion.
- Si una feature no tiene spec todavia, redactarla primero en `docs/specs/` siguiendo la plantilla de Spec Kit antes de tocar codigo relevante.
- Las specs deben describir el QUE y el POR QUE; los detalles de implementacion pertenecen a `plan.md`, `tasks.md`, README o codigo.

## Contexto del proyecto

- El sistema es un soporte hospitalario para radiografias de torax: pipeline de datos, modelo IA, API de inferencia, persistencia en NeonDB/MongoDB y orquestacion con Airflow.
- Las specs actuales cubren:
  - `001-sistema-soporte-hospitalario`
  - `002-pipeline-datos-radiografias`
  - `003-modelo-ia-radiografias`
  - `004-api-inferencia-radiografias`
  - `005-persistencia-datos-pipeline`
  - `006-infra-orquestacion`
- El sistema debe mantener la advertencia de soporte a decision, no diagnostico clinico final.
- No almacenar rutas absolutas locales en datos compartidos o persistidos; usar referencias portables.

## Trabajo con el repositorio

- Respetar la estructura existente: `src/pipeline`, `ml/models`, `src/services`, `dags`, `config`, `docs`.
- Mantener el dataset original intacto; los artefactos procesados viven en `ml/data/processed`.
- Preferir cambios pequenos y trazables. No reescribir specs, checklists o documentacion generada por el usuario salvo que el cambio solicitado lo requiera.

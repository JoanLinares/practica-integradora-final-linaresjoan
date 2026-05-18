# Implementation Plan: Portal web de administracion e inferencia clinica

**Spec**: [spec.md](spec.md)
**Branch**: `007-portal-web-administracion`
**Date**: 2026-05-12

## Technical Context

El portal Flask debe gestionar pacientes y radiografias de torax desde un flujo unico. NeonDB/PostgreSQL es el origen de verdad para pacientes e historial de inferencias; los archivos de imagen se conservan como artefactos locales con referencias relativas portables.

## Approach

- Crear tablas transaccionales del portal en NeonDB bajo el esquema `portal`.
- Usar el formulario de paciente para crear o actualizar datos administrativos y, opcionalmente, ejecutar inferencia con una radiografia asociada.
- Guardar la sospecha IA en el paciente solo despues de una inferencia del modelo.
- Mantener el historial como registro de ejecuciones del modelo: paciente, imagen, prediccion, confianza, probabilidades y fecha.
- Mantener la advertencia clinica de soporte a decision, no diagnostico final.

## Validation

- Compilar routers y servicios Python.
- Validar el JavaScript cuando haya runtime disponible.
- Probar que los endpoints devuelven error claro si NeonDB no esta configurada.
- Probar el flujo completo con NeonDB configurada y el artefacto del modelo disponible.

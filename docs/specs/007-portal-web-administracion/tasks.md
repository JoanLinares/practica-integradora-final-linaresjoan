# Tasks: Portal web de administracion e inferencia clinica

**Input**: [spec.md](spec.md), [plan.md](plan.md)

## Implementation

- [x] Revisar y actualizar la especificacion SDD para eliminar pacientes hardcodeados.
- [x] Documentar que la sospecha IA se deriva del modelo y no se introduce manualmente.
- [x] Crear persistencia NeonDB/PostgreSQL para pacientes e historial de inferencias del portal.
- [x] Reestructurar endpoints de pacientes para usar NeonDB.
- [x] Reestructurar el upload de radiografias para asociarlo al paciente guardado.
- [x] Quitar la seccion independiente de subida de imagenes y mover el input al formulario de paciente.
- [x] Documentar el prompt y las decisiones en el diario de desarrollo asistido por IA.
- [x] Ejecutar verificaciones de sintaxis y smoke tests posibles en local.
- [x] Incorporar el contexto clinico del formulario en la prioridad de soporte de cada inferencia.
- [x] Mostrar en el portal la prioridad ajustada y los factores del formulario sin reemplazar la clase de imagen.

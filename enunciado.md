# Sistema Inteligente de Soporte Hospitalario


## Contexto del proyecto

### El hospital laSalle Health Center , una organizacio n sanitaria de taman o medio en proceso de

### transformacio n digital, ha detectado diversas ineficiencias en la gestio n de sus datos clí nicos y

### operativos.

### Actualmente, el hospital dispone de grandes volu menes de datos generados diariamente

### (historiales clí nicos, registros de pacientes, pruebas diagno sticas, logs de sistemas, etc.), pero

### no cuenta con herramientas avanzadas que permitan:

- Extraer conocimiento u til a partir de estos datos
- Detectar patrones clí nicos relevantes
- Automatizar procesos internos
- Apoyar la toma de decisiones me dicas y operativas

### Ante esta situacio n, el hospital ha contratado a vuestro equipo como consultora tecnológica

### especializada en Inteligencia Artificial y Big Data.

## Objetivo del encargo

### El objetivo del proyecto es disen ar e implementar una solución informática basada en

### Inteligencia Artificial que permita:

- Analizar datos clí nicos y/o operativos
- Identificar patrones, anomalí as o clasificaciones relevantes
- Automatizar tareas repetitivas dentro del sistema
- Generar informacio n u til para la toma de decisiones

### La solucio n debera simular un sistema real de soporte hospitalario , aportando valor en un

### entorno sanitario.

## Alcance tecnológico

### La solucio n desarrollada debera integrar, como mí nimo, los siguientes componentes. Cada

### seccio n indica la asignatura y el profesor responsable de su evaluacio n:

**Modelo de Inteligencia Artificial**

### Se debera implementar un modelo de IA que permita resolver un problema concreto, como,

### por ejemplo:

- Clasificacio n de pacientes
- Prediccio n de enfermedades
- Segmentacio n de perfiles clí nicos

### El modelo debera estar justificado en funcio n del problema planteado.


**Procesamiento de datos / Big Data**

### El sistema debera trabajar con datos que presenten al menos una de las siguientes

### caracterí sticas:

- Volumen elevado
- Datos no estructurados (ej: ima genes me dicas)
- Integracio n de mu ltiples fuentes de datos

### Se debera disen ar un flujo de tratamiento de datos (pipeline), incluyendo:

- Ingesta
- Limpieza
- Transformacio n
- Ana lisis

**Automatización de procesos**

### El sistema debera incluir mecanismos de automatizacio n que mejoren la eficiencia operativa

### del hospital.

### Ejemplos:

- Generacio n automa tica de informes
- Enví o de alertas ante eventos relevantes
- Procesamiento automa tico de nuevos datos
- Organizacio n o movimiento de ficheros

**Visualización y comunicación de resultados**

### Se debera n presentar los resultados de forma clara mediante:

- Gra ficos
- Dashboards
- Informes interpretables

## Infraestructura y Sistemas de Big Data Aplicados

### El proyecto debera demostrar la capacidad de disen ar, desplegar y operar una infraestructura

### de datos que simule un entorno hospitalario real. No basta con procesar datos localmente: se

### requiere una arquitectura que refleje los principios de los sistemas de Big Data.

**Containerización y despliegue**

### Toda la infraestructura del proyecto debera estar containerizada utilizando Docker y

### orquestada mediante Docker Compose (o similar). El objetivo es que cualquier se pueda

### levantar el sistema completo con un solo comando.


### Se valorara :

- Definicio n clara de servicios (base de datos, procesamiento, API, dashboard, etc.)
- Separacio n de responsabilidades entre contenedores
- Uso de volu menes para persistencia de datos
- Variables de entorno y configuracio n externalizada
- Documentacio n del despliegue (README con instrucciones paso a paso)

**Pipeline de datos a escala**

### Se debera implementar un pipeline de datos completo que cubra las fases de ingesta,

### almacenamiento, procesamiento y servicio. El pipeline debe estar disen ado para poder

### escalar, aunque en el proyecto se trabaje con un volumen simulado.

### Requisitos mí nimos:

- **Ingesta:** mecanismo automatizado para incorporar nuevos datos al sistema (ficheros

### CSV, ima genes, APIs simuladas, etc.)

- **Almacenamiento:** uso combinado de al menos dos tipos de almacenamiento (por

### ejemplo: PostgreSQL para datos estructurados + MinIO/S3 o MongoDB para datos no

### estructurados como ima genes me dicas)

- **Procesamiento:** utilizacio n de al menos un framework de procesamiento de datos

### distribuido o escalable (Apache Spark/PySpark, Dask, o Apache Beam). Se debera

### justificar la eleccio n

- **Servicio:** los datos procesados debera n estar disponibles para su consumo (API REST,

### conexio n a dashboard, etc.)

**Monitorización y calidad de datos**

### El sistema debera incluir mecanismos ba sicos de: •

### Logging centralizado de los procesos del pipeline

- Validacio n de calidad de datos (deteccio n de registros incompletos, duplicados o

### corruptos)

- Alertas o notificaciones ante fallos en el procesamiento (puede ser un log, un email

### simulado o una entrada en el dashboard)

## Desarrollo Asistido por IA (Vibe Coding)

### En el contexto profesional actual, el desarrollo de software esta evolucionando ra pidamente

### gracias a las herramientas de IA generativa. Este proyecto requiere que se adopten activamente

### estas herramientas como parte integral del flujo de trabajo, no como un complemento opcional.

**Uso obligatorio de herramientas de IA para el desarrollo**

### Se debera utilizar al menos una herramienta de desarrollo asistido por IA durante el proyecto.

### Ejemplos de herramientas aceptadas:


- Claude Code
- GitHub Copilot
- Windsurf
- Antigravity
- Codex de OpenAI
- Google AI Studio con Gemini
- Cursor

**Metodología Spec-Driven Development (SDD)**

### El desarrollo del proyecto debera seguir, al menos parcialmente, una metodologí a de

### SpecDriven Development (SDD). Esto significa que antes de escribir co digo (o de pedirle a la IA

### que lo genere), se debera redactar una especificacio n clara de lo que se quiere construir.

### La especificacio n debera incluir, como mí nimo:

- Descripcio n funcional del componente o mo dulo
- Inputs y outputs esperados
- Restricciones te cnicas y de negocio
- Criterios de aceptacio n

### Esta especificacio n servira como prompt base para la herramienta de IA y debera entregarse

### como parte de la documentacio n del proyecto.

**Documentación del proceso de desarrollo con IA**

### Se debera entregar un diario de desarrollo con IA que documente co mo se ha utilizado la

### herramienta a lo largo del proyecto. Este diario es un entregable obligatorio y debe incluir:

- Herramientas utilizadas y justificacio n de la eleccio n
- Ejemplos representativos de prompts utilizados y su resultado
- Casos donde la IA acerto y casos donde hubo que corregir o iterar
- Reflexio n crí tica: que aporto la IA al proceso, que limitaciones se encontraron y co mo

### se superaron

- Estimacio n del impacto en productividad (tiempo ahorrado, calidad del co digo

### generado, etc.)


## Aprendizaje Automático y Redes Neuronales: Clasificación de Radiografías

### En este bloque, el equipo debera disen ar y desarrollar un mo dulo de Deep Learning orientado

### al ana lisis de ima genes me dicas. El propo sito de este ejercicio no es solo obtener un co digo

### funcional, sino que los alumnos demuestren autonomí a e iniciativa para investigar y justificar

### la solucio n te cnica ma s adecuada para el hospital.

**El Reto: Clasificación Triple**

### El sistema debe ser capaz de procesar radiografí as de to rax para clasificar a los pacientes en

### tres categorí as diferenciadas:

- Sana: Sin patologí as detectables.
- Neumoní a: Presencia de infeccio n bacteriana o viral esta ndar.
- COVID-19: Patrones especí ficos asociados a esta patologí a.

**Investigación y Desarrollo**

### A diferencia de otros mo dulos, aquí el equipo tiene libertad para investigar y decidir co mo

### abordar el problema. Se valorara la capacidad de bu squeda de soluciones utilizando

### herramientas de IA. Debere is documentar:

### 1. Eleccio n del Modelo: Investigar y decidir que tipo de arquitectura es la ma s eficiente

### para este caso (redes neuronales convolucionales, uso de modelos pre-entrenados,

### etc.).

### 2. Tratamiento de Datos: Determinar que pasos previos necesitan las ima genes

### (redimensionamiento, normalizacio n o te cnicas para aumentar el conjunto de datos)

### para que el modelo aprenda correctamente.

### 3. Integracio n: Co mo se conectara este modelo con el resto de la infraestructura

### (almacenamiento y procesamiento) disen ada en el proyecto.

**Evaluación y Criterio Clínico (El "Porqué")**

### La nota no dependera de conseguir un porcentaje de acierto (accuracy) perfecto. En un

### entorno sanitario, es ma s importante entender co mo se comporta el modelo que su e xito

### estadí stico. Es obligatorio:

- Analizar la Matriz de Confusio n: Identificar que tipos de errores comete el modelo (por

### ejemplo, si confunde COVID-19 con Neumoní a).

- Reflexio n Crí tica: Evaluar el impacto de estos errores desde un punto de vista me dico.

### ¿Que consecuencias tiene para el hospital un falso negativo en una enfermedad

### contagiosa?

- Justificacio n Te cnica: Explicar por que se han tomado ciertas decisiones durante el

### entrenamiento y cua les son las limitaciones reales del sistema desarrollado.



## Consideraciones éticas y legales

### Dado que el sistema trabaja con datos del a mbito sanitario, se debera incluir un ana lisis crí tico

### sobre:

- **Sesgos en los modelos de IA** (por ejemplo, desigualdades en los datos)
- **Riesgos en la toma de decisiones automatizadas**
- **Privacidad y protección de datos**
- **Limitaciones del sistema desarrollado**

### Este apartado es obligatorio y forma parte esencial del proyecto.

## Enfoque del proyecto

### El proyecto debe abordarse como un desarrollo real en un entorno profesional:

- Justificar decisiones te cnicas
- Documentar el proceso
- Evaluar resultados
- Detectar limitaciones

### No se trata u nicamente de que el sistema funcione, sino de que tenga sentido en un contexto

### real sanitario.

## Entregables

**Proyecto**

```
Se debera entregar un repositorio con el sistema completo, que incluya:
```
- Contenedores Docker con toda la infraestructura:
    o Modelos de Inteligencia Artificial
    o Base de datos
    o Pipeline de datos
    o API (si aplica)
    o Dashboard o sistema de visualizacio n
- Co digo organizado y estructurado correctamente
- Archivo docker-compose funcional
- Archivo README con instrucciones claras para ejecutar el sistema

```
El objetivo es que cualquier persona pueda levantar el proyecto completo con un u nico comando
siguiendo el README.
```

**Presentación**

- Duracio n: 10–15 minutos
- Explicacio n del problema y la solucio n propuesta
- Descripcio n de la arquitectura del sistema
- Demostracio n del funcionamiento (si es posible)
- Resultados obtenidos y conclusiones

**Memoria técnica**

```
Se debera entregar un documento que incluya los siguientes apartados:
```
**_Descripción del problema_**

- Contexto del proyecto
- Objetivos planteados

**_Datos_**

- Fuentes utilizadas
- Proceso de limpieza y transformacio n

**_Arquitectura del sistema_**

- Disen o del pipeline de datos
- Infraestructura utilizada (Docker, servicios, etc.)
- Relacio n entre los distintos componentes

**_Modelos de Inteligencia Artificial_**

- Justificacio n del modelo seleccionado
- Proceso de entrenamiento
- Evaluacio n mediante me tricas
- Resultados obtenidos

**_Automatizaciones_**

- Automatizaciones implementadas
- Integracio n dentro del sistema

**_Integraciones_**

- Flujo completo de datos
- Conexio n entre los diferentes mo dulos

**_Diario de desarrollo con IA_**

- Herramientas utilizadas
- Ejemplos de prompts
- Problemas encontrados y soluciones

**_Justificaciones técnicas_**

- Decisiones tomadas durante el desarrollo
- Alternativas consideradas

**_Reflexión crítica_**

- Limitaciones del sistema


- Posibles mejoras
- Aplicacio n en un entorno real

**_Consideraciones éticas y legales_**

- Sesgos en los datos o modelos
- Privacidad
- Riesgos del sistema

#Joan Linares y Gabriel perez 
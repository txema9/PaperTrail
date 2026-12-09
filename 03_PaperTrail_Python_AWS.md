# Brief de proyecto: PaperTrail

# Contexto común y reglas de trabajo

## Perfil y objetivo

El propietario de estos proyectos es estudiante de segundo curso del
ciclo formativo de Desarrollo de Aplicaciones Multiplataforma (DAM), en
España. Está construyendo un portfolio técnico para acompañar su
búsqueda de empleo después del periodo de prácticas.

Los proyectos deben transmitir el perfil de un estudiante que domina los
fundamentos de su formación y que ha decidido ampliar conocimientos por
iniciativa propia. No deben aparentar ser productos empresariales
desarrollados por un equipo sénior ni ejercicios artificialmente
simples.

El objetivo es disponer de proyectos pequeños o medianos, terminados,
ejecutables, bien documentados y defendibles en una entrevista técnica.
Se prioriza la calidad y la comprensión sobre la cantidad de
funcionalidades.

## Forma de trabajo con agentes de programación

Este documento es la primera especificación y el punto de entrada del
proyecto. Puede utilizarse con Codex, Claude Code, Gemini u otro agente
capaz de trabajar sobre un directorio local. No presupone un proveedor
concreto.

Al recibir este documento, el agente debe:

1.  Revisar el directorio y comprobar si está vacío o contiene archivos
    previos. No sobrescribir ni eliminar nada sin autorización.
2.  Analizar los requisitos y detectar decisiones técnicas que todavía
    estén abiertas.
3.  Proponer una arquitectura y un alcance inicial proporcionados al
    objetivo.
4.  Comprobar versiones, dependencias, licencias, requisitos de
    instalación, costes y disponibilidad actual de las tecnologías
    propuestas antes de adoptarlas.
5.  Crear la estructura inicial del proyecto y los documentos de trabajo
    propios del agente, adaptados a la herramienta utilizada. Por
    ejemplo, `AGENTS.md`, `CLAUDE.md` u otro mecanismo equivalente, pero
    solo si resulta útil y sin duplicar instrucciones innecesariamente.
6.  Crear o completar `SPEC.md`, `DECISIONS.md` y `DEVELOPMENT.md`,
    manteniendo este documento como brief original.
7.  Dividir el desarrollo en fases pequeñas y explicar qué se va a
    implementar antes de cada fase relevante.
8.  Desarrollar, ejecutar y probar el proyecto. No dar por terminada una
    funcionalidad solo porque el código esté escrito.
9.  Mantener actualizada la documentación técnica y preparar el manual
    de estudio solicitado.

El agente debe trabajar con autonomía razonable, pero no convertir el
proyecto en algo mucho más grande que lo descrito. Si encuentra una
limitación técnica o económica, debe proponer una alternativa y explicar
sus consecuencias antes de cambiar una decisión importante.

## Nivel y estilo del código

El código debe ser correcto, mantenible y coherente con el nivel de un
estudiante de segundo de DAM que está aprendiendo tecnologías
adicionales.

-   Evitar tanto el código deliberadamente rudimentario como las
    arquitecturas excesivamente sofisticadas.
-   No introducir patrones, capas, abstracciones, frameworks o
    dependencias por moda. Cada elemento debe resolver una necesidad
    real.
-   Priorizar nombres claros, funciones y clases con responsabilidades
    comprensibles y una estructura que el propietario pueda explicar.
-   Utilizar las convenciones habituales del lenguaje y del ecosistema.
-   Evitar soluciones mágicas, configuraciones opacas y dependencias
    innecesarias.
-   Mantener un alcance que permita comprender el recorrido completo de
    los datos.

### Comentarios del código

Los comentarios son una condición importante del proyecto. Deben parecer
notas personales de aprendizaje escritas por un estudiante para su yo
futuro: explicar por qué se tomó una decisión, qué hace una API o
concepto poco habitual, qué detalle puede resultar confuso al volver a
leer el código o qué limitación conviene recordar.

Ejemplo de tono adecuado:

``` java
// Duration permite calcular el tiempo entre dos fechas sin convertir
// manualmente las horas a minutos. Lo uso para comprobar el descanso.
Duration descanso = Duration.between(fin, inicio);
```

No escribir comentarios dirigidos al propietario como si el agente le
estuviera impartiendo una clase. Evitar comentarios que repitan
literalmente lo que ya expresa el código, comentarios grandilocuentes y
explicaciones línea por línea. Si una parte requiere una explicación
extensa, debe ir al manual de estudio.

No añadir errores, nombres malos ni malas prácticas deliberadamente para
que el código parezca humano. La naturalidad debe venir de un diseño
proporcionado y de comentarios útiles, no de degradar la calidad.

## Uso transparente de IA

El desarrollo puede estar ampliamente asistido por IA. No se debe
ocultar ni falsear esa participación.

-   Incluir una nota breve y natural en el README indicando que el
    proyecto se ha desarrollado con asistencia de herramientas de IA y
    que el propietario ha revisado, probado y adaptado el resultado.
-   No atribuir al propietario decisiones, implementaciones o
    conocimientos que no haya comprendido.
-   Registrar en `DECISIONS.md` las decisiones técnicas relevantes,
    incluidas las propuestas por el agente y las aceptadas por el
    propietario.
-   No insertar firmas, marcas o menciones de un proveedor de IA en cada
    archivo si no aportan valor.
-   El propietario debe poder explicar las partes principales del código
    antes de considerar el proyecto listo para portfolio.

## Git y GitHub: control exclusivo del propietario

La interacción con Git que modifica el repositorio queda reservada al
propietario. Esta regla no es negociable.

El agente puede inspeccionar el estado del repositorio y consultar
historial si es necesario, pero nunca debe ejecutar por iniciativa
propia:

-   `git add`
-   `git commit`
-   `git push`
-   `git reset`, `git rebase`, `git merge` u otras operaciones que
    alteren historial o ramas
-   comandos que publiquen, sobrescriban o eliminen contenido remoto

Tampoco debe crear commits con autoría del propietario ni modificar la
configuración de identidad de Git.

Cuando haya una unidad de trabajo terminada, el agente debe detenerse y
mostrar: 1. Qué se ha completado. 2. Qué archivos han cambiado. 3. Qué
pruebas se han ejecutado y su resultado. 4. Si hay archivos que conviene
excluir. 5. Los comandos exactos que recomienda ejecutar el propietario,
en el orden correcto, explicando brevemente su finalidad.

El propietario decidirá cuándo ejecutar manualmente `git add`,
`git commit` y `git push`. Los commits deben corresponder a cambios
reales y coherentes; no se deben retrasar artificialmente para simular
actividad.

El agente debe recordar que el propietario todavía está adquiriendo
soltura con Git. Debe proporcionar los comandos completos y evitar dar
por supuesto que conoce opciones o flujos avanzados.

## Documentación obligatoria por proyecto

El proyecto no se considera terminado hasta que existan y estén
revisados estos dos documentos:

### 1. Manual técnico

Documento orientado a entender el funcionamiento real de la aplicación.
Debe describir la arquitectura, los módulos, el recorrido de los datos,
las dependencias, la configuración, la ejecución, el almacenamiento, los
errores y las pruebas. Debe explicar las decisiones importantes y cómo
ampliar o mantener el proyecto.

### 2. Manual de estudio para entrevistas

Documento didáctico para que el propietario pueda estudiar y defender el
proyecto. Debe incluir: - Explicación general del problema y de la
solución. - Tecnologías, librerías y frameworks utilizados: qué son,
para qué sirven y por qué se eligieron. - Conceptos de programación y
arquitectura presentes en el código. - Explicación de las clases,
módulos, funciones y componentes importantes. - Decisiones técnicas y
alternativas descartadas. - Ejemplos de funcionamiento. - Limitaciones
conocidas y posibles mejoras. - Preguntas técnicas probables de
entrevista, con respuestas razonadas. - Qué partes debería saber
explicar o modificar sin ayuda.

No hace falta explicar cada línea. Sí hace falta explicar
suficientemente cada concepto que pueda ser relevante en una entrevista.
Diferenciar claramente lo que el propietario ha comprendido y practicado
de aquello que solo se ha incorporado como ampliación.

Los documentos pueden estar en `docs/`, por ejemplo
`docs/TECHNICAL_MANUAL.md` y `docs/STUDY_GUIDE.md`. El README debe
enlazarlos.

## Calidad mínima antes de publicar

-   Instalación y ejecución reproducibles siguiendo el README.
-   `.gitignore` adecuado al lenguaje y herramientas.
-   No incluir claves, tokens, contraseñas, datos personales ni archivos
    locales.
-   Dependencias justificadas y documentadas.
-   Pruebas automáticas para la lógica importante.
-   Datos de demostración no sensibles cuando sean útiles.
-   Errores tratados de forma comprensible.
-   Capturas o GIF de demostración solo si aportan valor y pueden
    generarse de forma sencilla.
-   Licencia elegida conscientemente; no añadir una licencia por defecto
    sin explicar sus implicaciones.
-   README sin frases genéricas de marketing ni clichés de redacción de
    IA.

## Alcance y comunicación

El propietario tiene tiempo limitado por sus estudios de DAM. No se
busca que estudie previamente cada tecnología ni que programe
manualmente todas las partes. El agente debe reducir la carga operativa,
pero facilitar comprensión progresiva.

No formular preguntas constantemente. Si una decisión es reversible y de
bajo impacto, elegir una opción razonable, documentarla y continuar.
Preguntar antes de decisiones con impacto importante en coste,
privacidad, seguridad, arquitectura, licencias o alcance.

Al finalizar cada fase, entregar un resumen breve y operativo. No
afirmar que algo funciona sin haberlo ejecutado o probado cuando sea
posible.

## 1. Idea y objetivo

**PaperTrail** será un pequeño sistema de procesamiento documental
orientado a eventos. Recibe documentos, registra sus metadatos, evita
procesar duplicados y mantiene un historial del resultado.

El proyecto busca introducir al propietario en conceptos prácticos de
AWS y arquitectura serverless mediante un caso de uso comprensible. La
prioridad es aprender el recorrido de un documento por los distintos
componentes, no desplegar una plataforma grande.

## 2. Flujo funcional propuesto

Un documento llega a una zona de entrada. El sistema: 1. Detecta la
llegada del archivo. 2. Calcula un hash para identificarlo y detectar
duplicados. 3. Extrae metadatos básicos: nombre, extensión, tamaño y
fecha. 4. Clasifica el documento por tipo mediante reglas sencillas. 5.
Registra el resultado y el estado del procesamiento. 6. Permite
consultar el historial y los errores.

La primera versión puede limitarse a PDF, TXT y Markdown, sin extraer
contenido complejo ni interpretar documentos con IA. La clasificación
inicial puede basarse en metadatos y reglas explícitas.

## 3. Arquitectura AWS candidata

Evaluar una arquitectura pequeña con servicios como:

-   **Amazon S3**: almacenamiento de archivos de entrada y, si conviene,
    procesados.
-   **AWS Lambda**: ejecutar el procesamiento cuando se produce un
    evento.
-   **Amazon DynamoDB**: guardar metadatos, estado y resultado.
-   **Amazon SQS**: desacoplar recepción y procesamiento si la
    complejidad lo justifica.
-   **Amazon CloudWatch**: consultar logs y errores.

No es obligatorio utilizar todos estos servicios. El agente debe
proponer la arquitectura mínima que demuestre conceptos útiles. Si SQS
añade más complejidad que valor en la primera versión, dejarlo como
ampliación documentada.

## 4. Desarrollo local y costes

La prioridad es desarrollar y probar localmente sin generar cargos de
AWS.

Evaluar primero: - AWS SAM CLI para emular localmente funciones Lambda y
APIs cuando corresponda. - Docker, si es requisito de la solución
elegida. - Pruebas unitarias de Python que no dependan de AWS. - Dobles
de prueba o emuladores para servicios como S3 y DynamoDB. - LocalStack u
otras alternativas locales, comprobando cuidadosamente qué servicios
están disponibles en la edición gratuita, sus limitaciones, licencia y
requisitos.

No asumir que un emulador reproduce todos los comportamientos de AWS.
Documentar las diferencias.

Antes de cualquier despliegue real: - Explicar qué recursos se
crearán. - Comprobar precios y condiciones vigentes. - Establecer
límites de gasto y alertas cuando sea posible. - Obtener autorización
expresa del propietario. - Proporcionar instrucciones para eliminar los
recursos y evitar costes posteriores.

Nunca crear recursos en una cuenta AWS, activar servicios de pago ni
introducir credenciales sin autorización expresa.

## 5. Tecnologías candidatas, no decisiones cerradas

-   Python en versión compatible con el runtime Lambda seleccionado.
-   Boto3 para interacción con servicios AWS, si procede.
-   AWS SAM CLI para empaquetado y ejecución local, sujeto a
    comprobación.
-   DynamoDB local o emulación equivalente, si se necesita.
-   Pytest para pruebas.
-   Docker cuando sea necesario para la emulación.

Comprobar versiones, licencias, requisitos, compatibilidad y costes
antes de cerrar las elecciones.

## 6. Diseño técnico

Separar: - Lógica de dominio: validación, hash, clasificación y
estados. - Adaptadores de entrada: evento S3 o entrada local de
prueba. - Persistencia: guardar y consultar metadatos. - Procesamiento:
orquestar los pasos. - Configuración: variables de entorno y perfiles
locales.

La lógica principal debe poder probarse sin conectarse a AWS. Esto
permitirá desarrollar y validar el comportamiento sin depender de
credenciales ni de servicios externos.

Incluir idempotencia: si el mismo evento llega más de una vez, el
sistema debe evitar duplicar el procesamiento o explicar cómo gestiona
esa situación.

## 7. Seguridad y configuración

-   No guardar claves AWS en el repositorio.
-   Utilizar perfiles o mecanismos estándar de credenciales.
-   Incluir `.env.example` solo si hay variables de configuración y
    nunca incluir secretos reales.
-   Añadir `.env` y archivos locales sensibles al `.gitignore`.
-   Aplicar permisos mínimos en cualquier configuración de despliegue.
-   No procesar archivos ejecutables ni confiar en el nombre o extensión
    como prueba suficiente del contenido.
-   Limitar tamaño y tipos de archivo en la primera versión.

## 8. Demostración

La demostración debe poder ejecutarse localmente y mostrar: 1. Recepción
de un documento de ejemplo. 2. Registro de sus metadatos. 3.
Clasificación. 4. Detección de un duplicado. 5. Consulta del historial y
de un error simulado.

Si la emulación de AWS es estable, mostrar también el flujo con los
servicios locales elegidos. El despliegue real será opcional y no
formará parte del criterio básico de finalización.

## 9. Fuera de alcance inicial

-   OCR avanzado.
-   Clasificación documental mediante IA.
-   Procesamiento de facturas con extracción contable.
-   Panel multiusuario y autenticación.
-   Integraciones con correo o almacenamiento de terceros.
-   Despliegue permanente en AWS.
-   Uso obligatorio de servicios de pago.

## 10. Primera tarea del agente

No desplegar nada ni solicitar credenciales al principio. Primero: 1.
Revisar este brief. 2. Dibujar el flujo de datos y proponer la
arquitectura mínima. 3. Comparar SAM, emulación local y pruebas con
dobles, indicando qué se puede ejecutar realmente sin coste. 4.
Comprobar versiones, requisitos, licencias y límites actuales. 5.
Identificar qué servicios son imprescindibles y cuáles opcionales. 6.
Definir el modelo de datos, estados e idempotencia. 7. Crear `SPEC.md`,
`DECISIONS.md`, `DEVELOPMENT.md` e instrucciones específicas del agente.
8. Presentar un plan de desarrollo local por hitos y esperar la
validación antes de cualquier despliegue.

## 11. Criterio de éxito

PaperTrail estará listo cuando el flujo documental pueda ejecutarse y
probarse localmente, registre metadatos y estados, detecte duplicados,
gestione errores y tenga una arquitectura cuya correspondencia con AWS
esté explicada. El README debe permitir reproducir la demo sin cuenta
AWS ni costes. Cualquier despliegue real será una ampliación
independiente autorizada por el propietario.

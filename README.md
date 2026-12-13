# PaperTrail

PaperTrail es una aplicación de terminal en Python que revisa los documentos de una carpeta, detecta duplicados por contenido y guarda un historial consultable de cada intento.

## Por qué lo construí

Después de [Contexto Cero](https://github.com/txema9/Contexto-Cero), donde trabajé en cómo consultar mis propios apuntes, me interesó lo que ocurre antes: cómo llega un documento, qué comprobaciones se hacen y cómo sé qué ha pasado si vuelvo a enviarlo o si algo falla. Quería probar S3 y Lambda en un proyecto propio, así que usé ese problema para explorar cómo se podría procesar un documento a partir de un evento de subida.

## Qué hace hoy

- Acepta PDF, TXT y Markdown según su extensión y un límite de tamaño configurable. Calcula la huella SHA-256 por bloques, sin cargar el archivo entero en memoria. No comprueba el formato interno ni extrae texto.
- Marca como duplicado un archivo con el mismo contenido que otro ya procesado, aunque tenga un nombre distinto. El nuevo intento queda registrado y apunta al original.
- Guarda en SQLite el resultado, los metadatos disponibles y la fecha UTC de cada intento, sin almacenar el contenido del archivo. Los rechazos incluyen un motivo, como una extensión no admitida, un tamaño excesivo o un archivo que no se pudo leer. La CLI permite consultar el historial por fechas.

PaperTrail incluye dos recorridos locales: la CLI con SQLite y una función Lambda ejecutada por SAM dentro de Docker, conectada a S3 y DynamoDB simulados con Moto. La plantilla describe la futura infraestructura AWS; no se han desplegado recursos reales.

## Ejecutar las pruebas

Se necesita Python 3.12. En Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

Las pruebas opcionales de los adaptadores AWS usan Moto. Para instalarlas:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-aws-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

La demo S3 → Lambda → DynamoDB se puede recorrer con Moto dentro del mismo proceso:

```powershell
.\.venv\Scripts\python.exe -m papertrail.aws_demo
```

Para probar además la función dentro del runtime de Lambda en un contenedor Docker, conectada a un servidor Moto temporal, instala las dependencias opcionales y ejecuta:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-aws-dev.txt
.\.venv\Scripts\python.exe -m papertrail.sam_demo
```

Esta demo requiere Docker y AWS SAM CLI instalados. Arranca Moto en un puerto local temporal, prepara un bucket y una tabla ficticios, invoca SAM con endpoints explícitos y comprueba el historial resultante. La opción `PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS` hace que el handler falle antes de llamar a servicios si falta alguno de los endpoints simulados. Al finalizar, el servidor temporal se detiene. No utiliza una cuenta AWS ni despliega recursos.

La plantilla `template.yaml` describe la futura configuración cloud y se valida con `sam validate --lint`. `events/sam-smoke.json` conserva una invocación corta que ignora prefijos ajenos; `papertrail.sam_demo` recorre el evento de entrada completo.

## Ejecutar la demo local

Desde la raíz del proyecto, en Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m papertrail process examples/incoming
.\.venv\Scripts\python.exe -m papertrail history --limit 20
```

La primera orden procesa los ejemplos de forma no recursiva. Verás documentos aceptados, dos archivos con el mismo contenido (uno se marca duplicado) y un archivo rechazado por extensión. La segunda consulta los intentos guardados en `data/papertrail.sqlite3`. Si vuelves a procesar la carpeta, los documentos ya aceptados aparecerán como duplicados.

Opciones disponibles: `--database ruta.sqlite3` elige otra base; `--max-size-bytes` cambia el límite por ejecución. En `history`, `--since AAAA-MM-DD` y `--until AAAA-MM-DD` filtran por fechas UTC y `--limit` controla el máximo de filas. Por ejemplo:

```powershell
.\.venv\Scripts\python.exe -m papertrail history --since 2026-12-01 --until 2026-12-31
```

La base de datos guarda metadatos y mensajes de estado, nunca el contenido del documento. Los archivos SQLite locales están excluidos por `.gitignore`.

### Salida de la demo local

La imagen presenta la salida real de la CLI al procesar los ejemplos del repositorio. Se muestra solo la información funcional, sin la ventana del escritorio ni la ruta local de la base temporal.

![PaperTrail: salida de la demo con documentos procesados, duplicado y rechazado](docs/screenshots/papertrail-cli-demo.png)

## Arquitectura: flujo local y diseño en AWS

**Flujo local:** la CLI lee una carpeta, pasa los archivos al núcleo de validación y deduplicación y registra el resultado en SQLite. El comando `history` consulta esa misma base de datos.

**Flujo orientado a eventos:** una subida a **S3** bajo `incoming/` genera un evento que procesa **Lambda**; **DynamoDB** conserva metadatos e historial. El handler y los adaptadores ya están implementados. En la demo local, `sam_demo` crea los objetos y el evento en Moto, invoca SAM y comprueba los resultados simulados. `template.yaml` describe la conexión automática para un futuro despliegue, que no forma parte del proyecto actual.

Los adaptadores usan Boto3 y sus pruebas emplean Moto, sin cuenta ni recursos AWS. La demo SAM exige endpoints locales explícitos y falla antes de crear los adaptadores si falta alguno. Moto simula APIs, pero no equivale a AWS ni verifica los permisos IAM del despliegue.

## Documentación

Seguí un enfoque de desarrollo guiado por especificaciones (SDD): definí los requisitos y criterios de aceptación en la especificación, registré las decisiones técnicas y organicé el trabajo por hitos. La demo y las pruebas automáticas permiten comprobar los casos clave: procesamiento, duplicados, rechazos e historial.

- [Brief original](03_PaperTrail_Python_AWS.md)
- [Especificación](SPEC.md)
- [Decisiones técnicas](DECISIONS.md)
- [Plan de desarrollo y opciones de emulación](DEVELOPMENT.md)
- [Manual técnico](docs/TECHNICAL_MANUAL.md)
- [Instrucciones para agentes](AGENTS.md)

El proyecto se ha desarrollado con asistencia de IA.

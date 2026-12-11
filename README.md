# PaperTrail

PaperTrail es una aplicación de terminal en Python que revisa los documentos de una carpeta, detecta duplicados por contenido y guarda un historial consultable de cada intento.

## Por qué lo construí

Después de [Contexto Cero](https://github.com/txema9/Contexto-Cero), donde trabajé en cómo consultar mis propios apuntes, me interesó lo que ocurre antes: cómo llega un documento, qué comprobaciones se hacen y cómo sé qué ha pasado si vuelvo a enviarlo o si algo falla. Quería probar S3 y Lambda en un proyecto propio, así que usé ese problema para explorar cómo se podría procesar un documento a partir de un evento de subida.

## Qué hace hoy

- Acepta PDF, TXT y Markdown según su extensión y un límite de tamaño configurable. Calcula la huella SHA-256 por bloques, sin cargar el archivo entero en memoria. No comprueba el formato interno ni extrae texto.
- Marca como duplicado un archivo con el mismo contenido que otro ya procesado, aunque tenga un nombre distinto. El nuevo intento queda registrado y apunta al original.
- Guarda en SQLite el resultado, los metadatos disponibles y la fecha UTC de cada intento, sin almacenar el contenido del archivo. Los rechazos incluyen un motivo, como una extensión no admitida, un tamaño excesivo o un archivo que no se pudo leer. La CLI permite consultar el historial por fechas.

El proyecto sigue en desarrollo y la demo funciona en local. El código incluye adaptadores para S3 y DynamoDB, con pruebas que simulan sus APIs. La función Lambda y el flujo completo por eventos aún no están implementados.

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

La plantilla `template.yaml` describe la futura conexión S3 → Lambda → DynamoDB. `sam local invoke` ejecuta la Lambda dentro de Docker; no despliega recursos. Para esta plantilla, el evento `events/sam-smoke.json` comprueba el arranque del runtime y que se ignoren prefijos ajenos. El flujo de S3 y DynamoDB está probado por separado con Moto; no se debe invocar un evento de entrada con SAM sin configurar primero endpoints locales para ambos servicios.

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

## Arquitectura: flujo local y diseño en AWS

**Flujo local:** la CLI lee una carpeta, pasa los archivos al núcleo de validación y deduplicación y registra el resultado en SQLite. El comando `history` consulta esa misma base de datos.

**Diseño orientado a eventos:** una subida a **S3** sería la entrada, **Lambda** recibiría la notificación y ejecutaría el procesamiento, y **DynamoDB** guardaría el resultado para consultarlo después. El adaptador de S3 ya comprueba el tamaño antes de descargar un objeto. El de DynamoDB ya guarda y consulta intentos y evita una segunda escritura con el mismo identificador de evento. La detección de archivos con el mismo contenido se hace por SHA-256 en el flujo local.

Los adaptadores usan Boto3 y sus pruebas emplean Moto, sin cuenta, credenciales reales ni recursos de AWS. Moto simula esas APIs, no un despliegue completo. El repositorio todavía no incluye la función Lambda ni un despliegue en AWS.

## Documentación

Seguí un enfoque de desarrollo guiado por especificaciones (SDD): definí los requisitos y criterios de aceptación en la especificación, registré las decisiones técnicas y organicé el trabajo por hitos. La demo y las pruebas automáticas permiten comprobar los casos clave: procesamiento, duplicados, rechazos e historial.

- [Brief original](03_PaperTrail_Python_AWS.md)
- [Especificación](SPEC.md)
- [Decisiones técnicas](DECISIONS.md)
- [Plan de desarrollo y opciones de emulación](DEVELOPMENT.md)
- [Instrucciones para agentes](AGENTS.md)

El proyecto se ha desarrollado con asistencia de IA.

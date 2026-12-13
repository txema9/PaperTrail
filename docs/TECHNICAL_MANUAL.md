# Manual técnico de PaperTrail

## Propósito y estado

PaperTrail recibe documentos, comprueba sus metadatos, calcula una huella SHA-256, clasifica por extensión y guarda el resultado de cada intento. Ofrece dos ejecuciones locales:

1. Una CLI con SQLite para procesar carpetas y consultar el historial.
2. Un handler Lambda ejecutado dentro del runtime Docker de SAM, conectado a S3 y DynamoDB simulados con Moto.

La plantilla `template.yaml` describe una arquitectura AWS posible, pero **no se ha desplegado**. La demo local no necesita cuenta ni credenciales AWS.

## Arquitectura

```mermaid
flowchart LR
    F[Carpeta local] --> CLI[CLI]
    E[Evento S3 de prueba] --> L[Lambda handler]
    S3[S3 local: Moto] --> L
    L --> D[Documentos temporales]
    CLI --> P[process_document]
    D --> P
    P --> I[inspect_document]
    P --> R{Repositorio}
    R --> Q[(SQLite)]
    R --> T[(DynamoDB local: Moto)]
    H[history] --> Q
```

El núcleo `process_document` se comparte entre la CLI y Lambda. Recibe una implementación del repositorio a través de un `Protocol`, de modo que no necesita conocer SQLite ni Boto3.

### Flujo local

`papertrail process` enumera los archivos directamente dentro de una carpeta, en orden por nombre y sin recorrer subcarpetas. Cada archivo se valida con `inspect_document`, se consulta si su hash ya fue procesado y se guarda como `PROCESSED`, `DUPLICATE` o `REJECTED` en SQLite. `papertrail history` consulta los intentos guardados.

### Flujo de eventos simulado

`papertrail.sam_demo` crea un servidor Moto temporal, un bucket versionado y una tabla DynamoDB. Sube ejemplos ficticios, construye un evento S3 y pide a SAM que invoque el handler en un contenedor Python 3.12. El handler descarga los objetos desde Moto, llama al mismo servicio de dominio y registra los resultados en DynamoDB simulado. Al final el script consulta el historial y detiene Moto.

La demo invoca el evento de forma explícita. No reproduce la entrega automática de notificaciones S3 ni el control de permisos IAM que tendría una cuenta real. `template.yaml` describe esa configuración para una futura ampliación.

## Módulos

| Archivo | Responsabilidad |
| --- | --- |
| `papertrail/models.py` | Categorías, estados y registros inmutables del dominio. |
| `papertrail/documents.py` | Comprueba existencia, tipo y tamaño; extrae fecha del sistema de archivos y calcula SHA-256 en bloques de 64 KiB. |
| `papertrail/processing.py` | Coordina inspección, búsqueda de duplicados y escritura a través de `DocumentRepository`. |
| `papertrail/repository.py` | Persistencia SQLite, índices y consulta de historial por fecha UTC. |
| `papertrail/cli.py` | Argumentos de `process` y `history`, salida legible y errores de uso. |
| `papertrail/aws_adapters.py` | Descarga versionada desde S3 y persistencia/consultas DynamoDB con Boto3. Acepta endpoints locales para Moto. |
| `papertrail/lambda_handler.py` | Interpreta registros `ObjectCreated`, filtra `incoming/`, identifica replays y llama al dominio. |
| `papertrail/aws_demo.py` | Flujo S3 → Lambda handler → DynamoDB simulado en el mismo proceso con Moto. |
| `papertrail/sam_demo.py` | Arranca Moto Server, prepara datos, ejecuta SAM en Docker y comprueba el historial remoto simulado. |
| `template.yaml` | Bucket S3 versionado, tabla DynamoDB, Lambda Python 3.12, evento S3 y permisos mínimos definidos para la demo. |

## Procesamiento, estados y datos

### Inspección

Se admiten `.pdf`, `.txt` y `.md`, sin distinguir mayúsculas y minúsculas en la extensión. El máximo predeterminado es 10 MiB (`10 * 1024 * 1024` bytes). El hash se obtiene leyendo bloques, por lo que la memoria usada no crece con el tamaño total del archivo.

La extensión solo sirve como regla de admisión y categoría: PaperTrail **no** inspecciona el formato binario, no extrae texto, no ejecuta OCR y no guarda el contenido en las bases de datos. En el recorrido Lambda el archivo descargado vive temporalmente y se elimina al cerrar el directorio temporal.

### Duplicados y reintentos

- **Duplicado de contenido:** el mismo SHA-256 ya tuvo un intento `PROCESSED`. Se guarda una nueva fila `DUPLICATE` con referencia al registro previo.
- **Replay de evento:** DynamoDB ya contiene el mismo `event_id`. El handler devuelve ese resultado sin descargar ni procesar el objeto otra vez.
- **Rechazo:** tipo, tamaño o lectura no cumplen las reglas; se guarda `REJECTED` con el motivo disponible.

El `event_id` se deriva mediante SHA-256 de bucket, clave S3 y versión del objeto; si `versionId` no está disponible, utiliza el `sequencer`. Cuando hay versión, tanto `HeadObject` como `DownloadFile` reciben ese `versionId`, para inspeccionar exactamente los bytes anunciados por la notificación.

### SQLite

La tabla `document_attempts` guarda id local, nombre, extensión, tamaño, fechas UTC, hash, categoría, estado y mensaje. Tiene índices para buscar por hash/estado y ordenar por fecha. El valor predeterminado de base es `data/papertrail.sqlite3`, excluido por `.gitignore`.

### DynamoDB

La clave primaria es `event_id`, con escritura condicional `attribute_not_exists` para detener duplicados del mismo evento. `ContentHashIndex` permite consultar documentos procesados por hash. `HistoryIndex` usa una partición fija `PAPERTRAIL` y una clave de orden con timestamp y event ID.

La consulta al índice de contenido es eventualmente consistente. Dos eventos distintos y simultáneos con el mismo contenido podrían pasar la consulta antes de que el otro quede visible; no se presenta esa consulta como una garantía de unicidad atómica por contenido. La escritura condicional sí protege la idempotencia por evento.

## Configuración y herramientas

| Ajuste | Uso |
| --- | --- |
| `PAPERTRAIL_TABLE_NAME` | Nombre de tabla DynamoDB; obligatorio para construir el adaptador si no se inyecta uno. |
| `PAPERTRAIL_MAX_SIZE_BYTES` | Límite de tamaño; por defecto 10 MiB. |
| `PAPERTRAIL_S3_ENDPOINT_URL` | Endpoint S3 simulado, vacío para configuración AWS normal. |
| `PAPERTRAIL_DYNAMODB_ENDPOINT_URL` | Endpoint DynamoDB simulado, vacío para configuración AWS normal. |
| `PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS` | Si es `true`, el handler exige ambos endpoints antes de crear clientes Boto3. |
| `AWS_REGION` / `AWS_DEFAULT_REGION` | Región Boto3; por defecto `us-east-1` si no existe ninguna. |

El modo SAM de `sam_demo` construye una plantilla temporal con `PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS=true`, además de pasar los dos endpoints. Si el archivo de variables se pierde o no se aplica, la función falla antes de llamar a los servicios. La plantilla que se podría desplegar mantiene el flag en `false`.

El script hace que Moto escuche temporalmente en las interfaces del host para que Docker Desktop pueda alcanzarlo por `host.docker.internal`; usa un puerto aleatorio y cierra el proceso al finalizar. No ejecutes una instancia permanente de ese servidor en una red compartida.

## Instalación y ejecución

Requisitos de la demo básica: Python 3.12. En PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m papertrail process examples/incoming
.\.venv\Scripts\python.exe -m papertrail history --limit 20
```

Para los adaptadores AWS y la demo SAM/Moto:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-aws-dev.txt
.\.venv\Scripts\python.exe -m papertrail.aws_demo
.\.venv\Scripts\python.exe -m papertrail.sam_demo
```

La ruta SAM también necesita Docker Desktop y AWS SAM CLI. Instala SAM CLI desde su [documentación oficial](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html); SAM es una herramienta independiente de las dependencias Python del proyecto.

Para ejecutar verificaciones:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
sam validate --lint --template-file template.yaml
```

Con solo `requirements-dev.txt` se ejecuta la suite base; las pruebas AWS se omiten cuando Moto no está instalado. Con `requirements-aws-dev.txt` quedan disponibles las pruebas Moto y en este entorno se han ejecutado 27 pruebas.

## Seguridad y límites

- Las demos locales utilizan datos ficticios y credenciales `testing` contra endpoints Moto explícitos; no requieren una identidad AWS.
- La CLI y las pruebas no envían documentos a servicios externos.
- No se ha ejecutado `sam deploy` ni se han creado recursos en una cuenta AWS.
- Moto no prueba paridad completa con S3/DynamoDB administrados. SAM valida el runtime y el contrato local, pero no IAM real, notificaciones administradas ni condiciones de concurrencia cloud.
- No hay interfaz web, autenticación, OCR, análisis interno del PDF, antivirus ni retención remota de documentos.
- No se incluye SQS, reintento gestionado, DLQ, alarmas CloudWatch ni política de eliminación cloud. Son ampliaciones, no capacidades actuales.

## Referencias

- [Runtimes administrados de AWS Lambda](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html)
- [Invocar funciones localmente con SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-using-invoke.html)
- [Moto Server Mode](https://docs.getmoto.org/en/stable/docs/server_mode.html)
- [SAM CLI en Windows](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

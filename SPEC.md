# Especificación de PaperTrail

## Objetivo

PaperTrail procesa documentos locales y registra metadatos, clasificación, resultado e historial. La primera versión debe funcionar sin cuenta AWS, credenciales ni cargos. El diseño deja claro cómo se trasladaría el flujo a AWS.

## Alcance de la primera versión

- Aceptar PDF, TXT y Markdown desde una carpeta de entrada.
- Calcular SHA-256 por bloques, validar extensión y límite de tamaño configurable.
- Registrar nombre, extensión, tamaño, fecha UTC, hash, categoría, estado y mensaje de error cuando corresponda.
- Clasificar con reglas transparentes basadas en extensión.
- Detectar reenvíos del mismo contenido y conservar un historial consultable.
- Exponer una demostración mediante CLI local, con documentos de ejemplo y un error reproducible.
- Mantener la lógica de dominio separada de entrada y persistencia para probarla sin AWS.

## Arquitectura inicial propuesta

CLI local → servicio de procesamiento → validación/hash/clasificación → repositorio SQLite → consulta de historial.

SQLite hace reproducible la demo en una instalación local y no requiere contenedor. Los límites de la primera versión son explícitos: no valida el contenido real de un PDF, no extrae texto/OCR y no ofrece autenticación o interfaz web.

## Correspondencia con AWS (ampliación, sin despliegue)

S3 (prefijo `incoming/`) → notificación S3 → Lambda → DynamoDB; CloudWatch recibe logs. La lógica de dominio se conserva y se añaden adaptadores para evento y persistencia AWS. SQS queda como evolución si se justifican reintentos, desacoplamiento o control de carga. Las notificaciones de S3 pueden entregarse más de una vez y fuera de orden; la clave idempotente debe basarse en bucket, clave y versión del objeto (o identificador equivalente), no solo en el hash, para distinguir cargas legítimas del mismo contenido.

No se crean recursos cloud como parte de esta especificación. Un despliegue requeriría una autorización separada y explicar recursos, costes, límites y eliminación.

## Tecnologías candidatas

- Python 3.12 es la versión local y el runtime probado con SAM. A fecha de 13 de diciembre de 2026, AWS mantiene `python3.12` como runtime administrado, con fecha de retirada publicada para el 31 de octubre de 2028. Comprobar la [tabla oficial de runtimes](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html) antes de un futuro despliegue.
- Biblioteca estándar (`hashlib`, `pathlib`, `sqlite3`, `logging`) para el núcleo y demo local.
- pytest 9.2.0 para pruebas del dominio, fijado en `requirements-dev.txt`.
- AWS SAM CLI y Docker para invocar la Lambda localmente. El runtime Docker y SAM CLI 1.175.0 están instalados en este entorno.
- No se añade emulador de AWS en el primer hito. DynamoDB Local sigue disponible, pero la documentación de AWS recomienda actualmente evaluar ExtendDB para desarrollo local; se decidirá cuando exista un adaptador DynamoDB que probar.

## Requisitos funcionales

1. Rechazar extensiones no permitidas y archivos por encima del límite configurado.
2. Procesar archivos sin cargar el contenido entero en memoria al calcular el hash.
3. Registrar tanto éxitos como fallos recuperables de cada intento.
4. No repetir el procesamiento de contenido ya registrado; informar que fue duplicado.
5. Poder consultar por fecha los documentos procesados y fallidos.
6. La demo debe ilustrar una carga válida, un duplicado y un error simulado.

## Requisitos de calidad y seguridad

- Ejecución local sin Docker, credenciales o conexión a AWS.
- No confiar en la extensión como prueba del formato interno.
- No guardar contenido del documento en la base de datos.
- Configuración explícita del directorio y tamaño máximo, con valores seguros documentados.
- SQL parametrizado y errores de usuario comprensibles.
- Secretos y artefactos locales excluidos del repositorio.
- Pruebas automáticas de hash, clasificación, validación, duplicados, historial y errores.

## Estados iniciales

`RECEIVED`, `PROCESSING`, `PROCESSED`, `DUPLICATE`, `REJECTED`, `FAILED`. En el prototipo local la actualización puede ser una sola transacción; se documentará que Lambda y DynamoDB necesitarán condiciones atómicas para la idempotencia concurrente.

## Criterios de aceptación

- Una persona puede instalar dependencias y ejecutar la demo siguiendo el README, sin AWS.
- La demo muestra metadatos, categoría, duplicado, historial y un fallo manejado.
- Las pruebas principales corren sin servicios externos.
- La configuración y limitaciones están documentadas.
- No se han creado recursos AWS. La ejecución local validada usa Moto y credenciales ficticias en los endpoints simulados; no necesita una identidad AWS.

## Estado de implementación

El núcleo actual está en `papertrail/`: valida existencia, tipo y tamaño del archivo, obtiene fecha de modificación UTC, clasifica por extensión y calcula SHA-256 leyendo bloques de 64 KiB. SQLite registra cada intento; `process_document` marca como `DUPLICATE` el contenido cuyo hash ya tuvo un intento `PROCESSED`, y conserva rechazos con su mensaje. La consulta del historial acepta límites y fechas UTC.

La base guarda los metadatos, hash y resultado, nunca el contenido. El flujo local registra sus estados finales (`PROCESSED`, `DUPLICATE`, `REJECTED`) en una sola operación; no modela eventos AWS ni estados transitorios (`RECEIVED`, `PROCESSING`). La CLI procesa archivos directamente dentro de una carpeta (sin recorrer subcarpetas) y permite consultar el historial por fecha UTC. No inspecciona el contenido real para verificar el formato.

Los adaptadores opcionales en `papertrail/aws_adapters.py` implementan descarga de objetos S3 con límite previo y repositorio de intentos en DynamoDB. Cuando la notificación incluye `versionId`, la Lambda consulta y descarga esa versión concreta para que el contenido corresponda a la identidad del evento; si el valor es `null`, usa la clave vigente y el secuenciador. `papertrail/lambda_handler.py` procesa notificaciones `ObjectCreated`, maneja replay y reutiliza el dominio. Moto prueba el flujo completo sin AWS, tanto en pruebas como en `papertrail.sam_demo`: el handler corre dentro de Docker y conecta con un servidor Moto separado. El modo local exige endpoints explícitos y falla antes de usar el SDK si faltan. `template.yaml` describe los recursos y permisos para una futura Lambda; no se despliega. SAM valida la plantilla e invoca el runtime local.

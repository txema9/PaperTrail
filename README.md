# PaperTrail

Sistema didáctico para procesar documentos, registrar metadatos y consultar su historial. La primera versión se desarrolla localmente; la integración con AWS será una ampliación que también se probará sin desplegar recursos reales.

## Estado del proyecto

El núcleo documental valida PDF, TXT y Markdown, limita el tamaño de entrada y calcula SHA-256 por bloques. SQLite registra intentos, clasifica duplicados por contenido y conserva rechazos. La CLI permite procesar una carpeta y consultar el historial.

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

## Arquitectura prevista

La CLI procesa una carpeta local y guarda metadatos en SQLite. Los adaptadores S3 y DynamoDB usan Boto3; Moto simula esas APIs en las pruebas, sin cuenta, credenciales ni recursos AWS. Moto no equivale a una emulación completa de AWS. No se crean ni despliegan recursos cloud.

## Documentación

- [Brief original](03_PaperTrail_Python_AWS.md)
- [Especificación](SPEC.md)
- [Decisiones técnicas](DECISIONS.md)
- [Plan de desarrollo y opciones de emulación](DEVELOPMENT.md)
- [Instrucciones para agentes](AGENTS.md)

Este proyecto se ha preparado con asistencia de herramientas de IA. La persona propietaria debe revisar, probar y adaptar el código y comprender sus partes principales antes de presentarlo como trabajo propio.

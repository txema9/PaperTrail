# PaperTrail

Sistema didáctico para procesar documentos, registrar metadatos y consultar su historial. La primera versión se desarrolla localmente; la integración con AWS será una ampliación que también se probará sin desplegar recursos reales.

## Estado del proyecto

El núcleo documental valida PDF, TXT y Markdown, limita el tamaño de entrada y calcula SHA-256 por bloques. SQLite registra intentos, clasifica duplicados por contenido y conserva rechazos para consultar el historial. La CLI y la demo guiada siguen pendientes.

## Ejecutar las pruebas

Se necesita Python 3.12. En Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

Todavía no hay una CLI de usuario. Para probar el flujo desde Python:

```python
from papertrail import SQLiteDocumentRepository, process_document

repository = SQLiteDocumentRepository("data/papertrail.sqlite3")
result = process_document("ejemplos/nota.txt", repository)
print(result.status, result.name, result.sha256)
print(repository.list_history())
```

La base de datos guarda metadatos y mensajes de estado, nunca el contenido del documento. Los archivos SQLite locales están excluidos por `.gitignore`.

## Arquitectura prevista

La primera demo procesará documentos desde una carpeta local y guardará metadatos en SQLite. El dominio se mantendrá independiente de los adaptadores. Más adelante se evaluará una ruta local AWS con pruebas Moto para adaptadores, AWS SAM CLI para invocar Lambda y, si merece la pena, LocalStack Hobby para una demostración integrada. No se crean recursos de AWS en este proyecto sin autorización específica.

## Documentación

- [Brief original](03_PaperTrail_Python_AWS.md)
- [Especificación](SPEC.md)
- [Decisiones técnicas](DECISIONS.md)
- [Plan de desarrollo y opciones de emulación](DEVELOPMENT.md)
- [Instrucciones para agentes](AGENTS.md)

Este proyecto se ha preparado con asistencia de herramientas de IA. La persona propietaria debe revisar, probar y adaptar el código y comprender sus partes principales antes de presentarlo como trabajo propio.

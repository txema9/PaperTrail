# PaperTrail

Sistema didáctico para procesar documentos, registrar metadatos y consultar su historial. La primera versión se desarrolla localmente; la integración con AWS será una ampliación que también se probará sin desplegar recursos reales.

## Estado del proyecto

El núcleo documental ya valida PDF, TXT y Markdown, limita el tamaño de entrada, calcula SHA-256 por bloques y devuelve metadatos y una categoría basada en la extensión. Persistencia, deduplicación, historial y CLI siguen pendientes.

## Ejecutar las pruebas

Se necesita Python 3.12. En Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

La aplicación todavía no tiene una demo de usuario ejecutable; estas pruebas validan el núcleo implementado hasta ahora.

## Arquitectura prevista

La primera demo procesará documentos desde una carpeta local y guardará metadatos en SQLite. El dominio se mantendrá independiente de los adaptadores. Más adelante se evaluará una ruta local AWS con pruebas Moto para adaptadores, AWS SAM CLI para invocar Lambda y, si merece la pena, LocalStack Hobby para una demostración integrada. No se crean recursos de AWS en este proyecto sin autorización específica.

## Documentación

- [Brief original](03_PaperTrail_Python_AWS.md)
- [Especificación](SPEC.md)
- [Decisiones técnicas](DECISIONS.md)
- [Plan de desarrollo y opciones de emulación](DEVELOPMENT.md)
- [Instrucciones para agentes](AGENTS.md)

Este proyecto se ha preparado con asistencia de herramientas de IA. La persona propietaria debe revisar, probar y adaptar el código y comprender sus partes principales antes de presentarlo como trabajo propio.
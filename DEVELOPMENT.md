# Desarrollo

## Entorno comprobado

- Python 3.12.10.
- pytest 9.2.0 instalado en `.venv` desde `requirements-dev.txt`; `pip check` no detectó dependencias rotas.
- Docker, AWS SAM CLI y Java no están disponibles en PATH.
- La primera parte del dominio usa únicamente la biblioteca estándar de Python. El entorno de pruebas queda fuera del repositorio mediante `.gitignore`.
- La carpeta ya contiene un repositorio Git en la rama `master`, conectado a `origin`.

## Hitos

1. **Diseño base:** especificación, decisiones y plan creados. La ruta local se mantiene como primera entrega.
2. **Núcleo de dominio:** implementados validación de extensión y tamaño, cálculo SHA-256 por bloques, categoría y metadatos UTC. La suite actual tiene 19 pruebas para el dominio, persistencia e interfaz de terminal.
3. **Persistencia e historial local:** completado. SQLite registra intentos; el servicio local deduplica por SHA-256 y guarda rechazos; el historial admite filtro temporal y límite.
4. **CLI y demo:** completado. `python -m papertrail process` recorre una carpeta no recursiva y muestra metadatos, hash, duplicados y rechazos; `history` permite consultar por fechas UTC. Los ejemplos reproducen las salidas principales sin AWS.
5. **Adaptador AWS local (sin despliegue):** decidir su alcance una vez terminada la demo local. Moto puede probar los adaptadores Python de S3/DynamoDB; SAM CLI puede ejecutar Lambda local con Docker. LocalStack Hobby es candidato para integrar S3/Lambda/DynamoDB en local; su plan gratuito requiere cuenta/token y limita el uso a fines personales, educativos o no comerciales. DynamoDB Local no exige cuenta AWS, pero no reproduce varias características del servicio gestionado.
6. **Documentación final:** manual técnico y guía de estudio para entrevistas, tras verificar la demo y sus límites reales.

## Evaluación de simulación AWS

| Opción | Qué aporta | Coste de AWS | Requisitos y límites |
| --- | --- | --- | --- |
| Dobles propios | Pruebas unitarias del dominio y errores controlados | Ninguno | No prueban el comportamiento de SDK ni de AWS |
| Moto | Simula APIs como S3 y DynamoDB para código Python/Boto3 | Ninguno | Cobertura y comportamiento no son idénticos a AWS; versión consultada declara Apache-2.0 y Python >=3.10 |
| DynamoDB Local | Ejecuta el motor local y permite conectar un SDK al endpoint local | Ninguno; sin cuenta AWS | Está orientado a desarrollo/pruebas y tiene diferencias de consistencia, capacidad, regiones y otras funciones |
| AWS SAM CLI | Construye/ejecuta una Lambda localmente y acepta eventos de prueba | Ninguno mientras se use `sam local`; no desplegar | Necesita Docker e imágenes de runtime; no simula por sí solo todos los servicios AWS |
| LocalStack Hobby | Integra servicios locales, incluidos S3, Lambda y DynamoDB según su tabla actual | Ninguno para su plan Hobby | Docker, registro y token; uso limitado a una persona y a fines personales/educativos/no comerciales |

**Ruta recomendada:** SQLite y CLI locales están listas. El siguiente hito es evaluar un adaptador AWS local y pruebas con Moto; después se decidirá si el valor de una demo multi-servicio con LocalStack justifica Docker y el registro. SAM local puede añadirse para mostrar el runtime Lambda. No se instalará nada de esa fase ni se pedirán credenciales AWS antes de comprobar compatibilidad y necesidad.

## Comandos de desarrollo

En Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

Los comandos locales no acceden a AWS. La carpeta `.venv` y los ficheros de base de datos están ignorados por Git. En el futuro, SAM local necesitará Docker; el plan Hobby de LocalStack también necesita registro/token. Desplegar con `sam deploy` o crear recursos en una cuenta AWS queda fuera de estos comandos y requiere autorización específica previa.

## Fuentes técnicas consultadas

- [Pytest 9.2.0 en PyPI](https://pypi.org/project/pytest/9.2.0/)
- [Licencia y versiones de Moto en PyPI](https://pypi.org/project/moto/)
- [AWS SAM CLI `sam local invoke`](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-local-invoke.html)
- [Instalación y licencia de Docker Desktop para Windows](https://docs.docker.com/desktop/setup/install/windows-install/)
- [Precios y licencias de LocalStack](https://docs.localstack.cloud/aws/licensing/)
- [Términos de LocalStack Hobby](https://www.localstack.cloud/legal/terms-of-service)
- [Descarga y ejecución de DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html)
- [Diferencias de DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.UsageNotes.html)

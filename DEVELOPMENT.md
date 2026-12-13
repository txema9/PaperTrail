# Desarrollo

## Entorno comprobado

- Python 3.12.10.
- pytest 9.2.0 instalado en `.venv` desde `requirements-dev.txt`; `pip check` no detectó dependencias rotas.
- Docker Desktop funciona localmente; AWS SAM CLI 1.175.0 está instalado en `.sam-cli/` y no se añadió al entorno global. Java no es necesario para los hitos actuales.
- La primera parte del dominio usa únicamente la biblioteca estándar de Python. El entorno de pruebas queda fuera del repositorio mediante `.gitignore`.
- La carpeta ya contiene un repositorio Git en la rama `master`, conectado a `origin`.

## Hitos

1. **Diseño base:** especificación, decisiones y plan creados. La ruta local se mantiene como primera entrega.
2. **Núcleo de dominio:** implementados validación de extensión y tamaño, cálculo SHA-256 por bloques, categoría y metadatos UTC. La suite base tiene 19 pruebas; las pruebas opcionales de adaptadores y Lambda añaden 8 pruebas con Moto (27 en total).
3. **Persistencia e historial local:** completado. SQLite registra intentos; el servicio local deduplica por SHA-256 y guarda rechazos; el historial admite filtro temporal y límite.
4. **CLI y demo:** completado. `python -m papertrail process` recorre una carpeta no recursiva y muestra metadatos, hash, duplicados y rechazos; `history` permite consultar por fechas UTC. Los ejemplos reproducen las salidas principales sin AWS.
5. **Adaptadores AWS, Lambda y Moto:** handler implementado para notificaciones `ObjectCreated` de S3; procesa la versión concreta del objeto cuando el evento proporciona `versionId`, conserva `event_id` basado en bucket/clave/versión (o secuenciador), evita reejecutar eventos ya guardados y delega hash/categoría en el dominio. La demo `papertrail.sam_demo` integra S3 → Lambda → DynamoDB simulados: SAM ejecuta la Lambda en Docker y se conecta a Moto Server por endpoints locales. La protección `PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS` impide que este modo continúe si falta cualquier endpoint. `sam validate --lint` y el recorrido end-to-end pasan; no se despliega nada.
6. **Documentación final:** manual técnico público, README actualizado y guía de estudio local privada completados. La guía distingue las tareas operativas realizadas por el propietario del código y las pruebas añadidas con asistencia.

## Evaluación de simulación AWS

| Opción | Qué aporta | Coste de AWS | Requisitos y límites |
| --- | --- | --- | --- |
| Dobles propios | Pruebas unitarias del dominio y errores controlados | Ninguno | No prueban el comportamiento de SDK ni de AWS |
| Moto | Simula APIs como S3 y DynamoDB para código Python/Boto3 | Ninguno | Cobertura y comportamiento no son idénticos a AWS; versión consultada declara Apache-2.0 y Python >=3.10 |
| DynamoDB Local | Ejecuta el motor local y permite conectar un SDK al endpoint local | Ninguno; sin cuenta AWS | Está orientado a desarrollo/pruebas y tiene diferencias de consistencia, capacidad, regiones y otras funciones |
| AWS SAM CLI | Construye/ejecuta una Lambda localmente y acepta eventos de prueba | Ninguno mientras se use `sam local`; no desplegar | Necesita Docker e imágenes de runtime; no simula por sí solo todos los servicios AWS |
| LocalStack Hobby | Integra servicios locales, incluidos S3, Lambda y DynamoDB según su tabla actual | Ninguno para su plan Hobby | Docker, registro y token; uso limitado a una persona y a fines personales/educativos/no comerciales |

**Ruta recomendada:** SQLite, CLI y el flujo Lambda probado con Moto están listos. `sam validate --lint` y `papertrail.sam_demo` ejecutan el runtime Docker y prueban el evento de entrada completo contra S3/DynamoDB simulados. LocalStack sigue opcional: solo se añadirá si aporta valor frente a Moto y SAM local. No se despliegan recursos ni se necesitan credenciales AWS para estas fases.

## Comandos de desarrollo

En Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```

Los comandos de pruebas y `papertrail.sam_demo` no usan AWS real. La carpeta `.venv`, `.sam-cli` y los ficheros de base de datos están ignorados por Git. `sam deploy` y la creación de recursos en una cuenta AWS no forman parte de estas fases.

Para probar la integración Lambda con el simulador, instala los extras opcionales y ejecuta:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-aws-dev.txt
.\.venv\Scripts\python.exe -m papertrail.sam_demo
```

## Fuentes técnicas consultadas

- [Pytest 9.2.0 en PyPI](https://pypi.org/project/pytest/9.2.0/)
- [Boto3 1.44.23 en PyPI](https://pypi.org/project/boto3/1.44.23/)
- [Moto 5.2.7 en PyPI](https://pypi.org/project/moto/5.2.7/)
- [Instalación y selección de servicios Moto](https://docs.getmoto.org/en/latest/docs/getting_started.html)
- [Moto Server](https://docs.getmoto.org/en/stable/docs/server_mode.html)
- [Invocación local y archivo de variables SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-using-invoke.html)
- [Licencia y versiones de Moto en PyPI](https://pypi.org/project/moto/)
- [AWS SAM CLI `sam local invoke`](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-local-invoke.html)
- [Instalación y licencia de Docker Desktop para Windows](https://docs.docker.com/desktop/setup/install/windows-install/)
- [Precios y licencias de LocalStack](https://docs.localstack.cloud/aws/licensing/)
- [Términos de LocalStack Hobby](https://www.localstack.cloud/legal/terms-of-service)
- [Descarga y ejecución de DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html)
- [Diferencias de DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.UsageNotes.html)

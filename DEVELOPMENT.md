# Desarrollo

## Entorno inspeccionado

- Python local: 3.12.10.
- Docker, AWS SAM CLI y pytest no están disponibles en PATH en el momento de la inspección.
- El directorio inicial contiene únicamente `03_PaperTrail_Python_AWS.md`; no hay repositorio Git inicializado.

## Hitos propuestos

1. **Diseño base:** validar este documento, definir estados, modelo de datos, límites y arquitectura local/AWS. Crear documentación inicial.
2. **Núcleo de dominio:** modelos, validación, SHA-256, clasificación, estados e idempotencia con pruebas unitarias.
3. **Persistencia e historial local:** SQLite, esquema versionado sencillo, consulta de registros y tratamiento de errores.
4. **CLI y demo:** procesar carpeta de entrada; preparar ejemplos para éxito, duplicado y error; completar README y `.gitignore`.
5. **Adaptador AWS como ampliación:** template SAM mínimo, Lambda y DynamoDB/S3; decidir pruebas locales y compatibilidad de runtime. Sin desplegar.
6. **Documentación final:** manual técnico y guía de estudio para entrevistas, tras validar el comportamiento real.

Cada hito se revisa antes de iniciar el siguiente. Los comandos de Git se entregan al propietario, según la regla del brief.

## Comandos previstos

En Windows PowerShell, una vez acordado el hito de implementación:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest
```

La primera versión no requiere Docker ni AWS. Si se incorpora `sam local invoke`, instalar AWS SAM CLI y Docker será un requisito de esa fase; SAM ejecuta la función dentro de un contenedor local.

## Fuentes técnicas consultadas

- [Runtimes Python de AWS Lambda](https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html)
- [Invocar funciones localmente con AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-using-invoke.html)
- [Instalar Docker para AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-docker.html)
- [Amazon S3 Event Notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [DynamoDB Local y alternativas locales](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html)

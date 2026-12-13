# Decisiones técnicas

## Registro

### D-001 — Demo local como primer destino

- Estado: propuesta para validar en el primer hito.
- Contexto: el objetivo es aprender el recorrido documental y mantener coste cloud en cero.
- Decisión: implementar primero el flujo con CLI y SQLite, separando el dominio de persistencia y entrada.
- Alternativas: desplegar directamente sobre S3/Lambda/DynamoDB o emular todos los servicios desde el inicio.
- Motivo: la demo sigue siendo ejecutable sin credenciales ni Docker; el modelo AWS se incorpora después como adaptación gradual.
- Consecuencia: la demo inicial enseña el dominio y persistencia local, pero no demuestra equivalencia completa con los servicios AWS.

### D-002 — No incluir SQS en la primera arquitectura

- Estado: propuesta para validar en el primer hito.
- Contexto: un único consumidor Lambda basta para enseñar eventos; otra cola agrega configuración y conceptos.
- Decisión: S3 → Lambda → DynamoDB como mapa AWS inicial; dejar SQS para una ampliación motivada por necesidades de reintento o carga.
- Consecuencia: se debe tratar explícitamente la entrega al menos una vez y la idempotencia. AWS documenta que las notificaciones S3 pueden repetirse y llegar fuera de orden.

### D-003 — SHA-256 y separación entre duplicado de evento y de contenido

- Estado: propuesta para validar en el primer hito.
- Decisión: usar SHA-256 por bloques como huella de contenido; conservar también un identificador de carga/evento para no confundir un reintento de la misma carga con una nueva carga legítima del mismo archivo.
- Consecuencia: habrá que definir cómo se muestran ambos casos en historial y en el adaptador AWS.

### D-004 — Dependencias pequeñas

- Estado: propuesta para validar en el primer hito.
- Decisión: usar biblioteca estándar para el código de aplicación, pytest como dependencia de desarrollo y aplazar boto3 hasta que exista una integración AWS concreta.
- Consecuencia: menos instalación inicial; los tests de adaptadores AWS llegarán con esa fase.

### D-005 — Autoría y control Git

- Estado: regla original del brief, sustituida para este proyecto por delegación expresa del propietario.
- Decisión: Codex puede preparar, crear y subir commits al terminar cada bloque autorizado por el mensaje «siguiente», usando la identidad `txema9 <jotaemepe23@gmail.com>`. El propietario controla el ritmo y no se altera el historial publicado con force-push.
- Consecuencia: cada commit representa trabajo real completado y verificado. Tras el push se informa el hash y se espera la siguiente indicación.

### D-006 — Herramientas de prueba y emulación sin cargos de AWS

- Estado: aplicada para Moto y SAM local; LocalStack permanece opcional.
- Decisión de trabajo: conservar la demo local con SQLite y añadir adaptadores Boto3 de S3/DynamoDB probados con Moto. AWS SAM CLI podrá invocar la función Lambda localmente. Evaluar LocalStack Hobby para un recorrido integrado si aporta valor; DynamoDB Local queda como alternativa.
- Motivo: las pruebas no requieren una cuenta AWS ni recursos facturables. SAM ejecuta Lambda dentro de Docker pero no reemplaza todos los servicios. Moto simula APIs para pruebas y no equivale al servicio real. LocalStack incluye S3, Lambda y DynamoDB en Hobby, pero requiere registro y token, y su licencia gratuita se limita a uso personal, educativo y no comercial.
- Compatibilidad/licencias comprobadas el 9 de diciembre de 2026: AWS SAM CLI usa Apache-2.0; Moto publicado en PyPI declara Apache-2.0 y Python >=3.10; Docker Desktop es gratuito para educación y uso personal; LocalStack Hobby es gratuito para uso educativo/no comercial y requiere cuenta. DynamoDB Local se ejecuta localmente sin cuenta AWS, con diferencias documentadas frente al servicio gestionado.
- Límites: no se asume paridad completa con AWS. Docker y SAM CLI se instalaron para la invocación local; no se ha creado una cuenta LocalStack ni desplegado recursos AWS.
- Referencias actuales: [Moto en PyPI](https://pypi.org/project/moto/), [licencias de LocalStack](https://docs.localstack.cloud/aws/licensing/), [condiciones de LocalStack Hobby](https://www.localstack.cloud/legal/terms-of-service), [SAM local invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-local-invoke.html), [DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.DownloadingAndRunning.html), [límites de DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.UsageNotes.html) y [licencia de Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/).

### D-007 — Versión de pytest para desarrollo

- Estado: aplicada en el entorno local.
- Decisión: fijar `pytest==9.2.0` en `requirements-dev.txt`; pytest no es dependencia de ejecución.
- Motivo: la versión consultada declara Python >=3.10, incluye Python 3.12 entre sus clasificadores y usa licencia MIT. El paquete se instaló en `.venv`, excluido por `.gitignore`.
- Referencias: [pytest 9.2.0 en PyPI](https://pypi.org/project/pytest/9.2.0/) y [guía de instalación en entorno virtual](https://docs.pytest.org/en/stable/getting-started.html).

### D-008 — Historial local en SQLite

- Estado: aplicada.
- Decisión: registrar cada intento en una tabla SQLite con metadatos, resultado, mensaje y fecha UTC. Deduplicar solo contra un intento `PROCESSED` previo con el mismo SHA-256; guardar una fila `DUPLICATE` para que el reenvío también aparezca en el historial.
- Motivo: conserva trazabilidad sin guardar el documento ni requerir servicios externos. La consulta por rango temporal cubre la demo y prepara el concepto de historial para un adaptador posterior.
- Límite: la verificación de hash y la inserción no son una operación atómica entre procesos; este prototipo local es de un usuario. Para eventos Lambda concurrentes se necesitará una escritura condicional en el almacén remoto y una clave de idempotencia de evento, además de la huella de contenido.

### D-009 — Adaptadores AWS probados con Moto

- Estado: aplicada.
- Decisión: probar las llamadas Boto3 de S3 y DynamoDB con Moto, fijando dependencias opcionales fuera del entorno base.
- Motivo: demuestra integración con el SDK sin cuenta, credenciales, contenedores ni cargos de AWS, y mantiene sin cambios la instalación de la demo local.
- Diseño: S3 valida `ContentLength` antes de descargar a un temporal y reemplaza el destino al terminar. DynamoDB usa `event_id` como clave primaria condicional, un índice para buscar por SHA-256 y otro ordenado por fecha para el historial. Repetir un `event_id` devuelve el registro existente. Las consultas de contenido mediante GSI son eventualmente consistentes; Moto tampoco sustituye pruebas en el servicio gestionado.
- Compatibilidad y licencia comprobadas el 11 de diciembre de 2026: [Boto3 1.44.23](https://pypi.org/project/boto3/1.44.23/) y [Moto 5.2.7](https://pypi.org/project/moto/), Apache-2.0 y Python >=3.10; la [guía de Moto](https://docs.getmoto.org/en/latest/docs/getting_started.html) recomienda instalar solo las extensiones necesarias.

### D-010 — Lambda S3 y verificación SAM local

- Estado: aplicada.
- Decisión: conectar eventos `ObjectCreated` del prefijo `incoming/` con una Lambda Python 3.12 y DynamoDB; exigir una identidad estable del evento, guardar el historial mediante el repositorio común y mantener la deduplicación por contenido. Verificar el contrato S3/DynamoDB con Moto y el arranque real del runtime con `sam local invoke` usando un evento fuera del prefijo.
- Motivo: las notificaciones S3 pueden repetirse, y la prueba local debe validar el runtime sin credenciales ni llamadas a servicios remotos. El evento de humo comprueba que la función ignora entradas que no pertenecen al flujo.
- Límites: la plantilla SAM describe recursos cloud pero no se despliega. SAM local y Moto no prueban permisos IAM ni equivalencia completa con AWS. No ejecutar el evento de entrada con SAM hasta configurar endpoints locales para ambos adaptadores.
- Herramientas: AWS SAM CLI 1.175.0, instalado en el entorno aislado `.sam-cli/` excluido de Git; runtime local Python 3.12 ejecutado con Docker.
- Referencias: [SAM local invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-command-reference-sam-local-invoke.html), [runtime Python de Lambda](https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html).

### D-011 — Descargar la versión exacta anunciada por S3

- Estado: aplicada.
- Decisión: pasar el `versionId` de la notificación tanto a `HeadObject` como a `DownloadFile` cuando no sea nulo. Así, la comprobación de tamaño, fecha de modificación y contenido se refieren a la misma versión que identifica el evento.
- Motivo: consultar una clave sin su versión puede leer un objeto posterior si la clave se sobrescribe antes de que Lambda procese una notificación atrasada.
- Límite: los eventos sin versión utilizable dependen del `sequencer` para identidad, pero S3 solo ofrece por clave la versión actual. La plantilla activa versionado en el bucket de ejemplo.

### D-012 — Integración local de SAM con Moto Server

- Estado: aplicada.
- Decisión: para probar el handler dentro del contenedor Lambda, ejecutar Moto Server como proceso local separado y pasar a SAM endpoints explícitos para S3 y DynamoDB. `papertrail.sam_demo` prepara datos ficticios, invoca la función, consulta el historial y detiene el servidor.
- Motivo: las pruebas Moto dentro del mismo proceso no comparten memoria con una Lambda que SAM ejecuta en Docker. Moto Server expone las APIs simuladas por HTTP para compartir el mismo estado entre ambos procesos.
- Seguridad: `PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS=true` en la invocación local obliga a configurar los dos endpoints; ante una configuración incompleta, la Lambda falla antes de crear adaptadores Boto3. La plantilla deja la opción desactivada para una futura ejecución cloud configurada normalmente. No se incluye una cuenta ni credenciales AWS.
- Dependencia: `moto[server,s3,dynamodb]==5.2.7` instala el servidor y los servicios que se usan, aislado en `.venv`.
- Límites: el simulador no reproduce totalmente AWS. El servidor escucha temporalmente en las interfaces del host para que Docker Desktop pueda alcanzarlo y se cierra al terminar la demo. No desplegar la plantilla como parte de esta fase.
- Referencias: [Moto Server Mode](https://docs.getmoto.org/en/stable/docs/server_mode.html), [variables de entorno para `sam local invoke`](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-cli-using-invoke.html).

### D-013 — Manual técnico público y guía de estudio privada

- Estado: aplicada.
- Decisión: mantener el manual técnico en `docs/TECHNICAL_MANUAL.md`, enlazado desde el README. Crear `STUDY_GUIDE_PRIVATE.md` para preparar la explicación personal del proyecto y excluirlo mediante `.gitignore`.
- Motivo: el repositorio público debe explicar y permitir ejecutar el sistema; las notas de estudio y entrevista son material de preparación del propietario.
- Transparencia: la guía separa las tareas operativas confirmadas del propietario del código y las pruebas añadidas con asistencia de IA. No atribuye al propietario conocimientos que todavía no haya demostrado.

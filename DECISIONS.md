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

- Estado: regla del brief.
- Decisión: la persona propietaria ejecuta las operaciones que modifican el repositorio (`git add`, `git commit`, `git push` y cambios de historial). No se cambiará la identidad Git ni se crearán commits en su nombre.
- Consecuencia: al cerrar cada unidad entregaré estado, archivos y comandos recomendados para que el propietario decida cuándo registrar el cambio.

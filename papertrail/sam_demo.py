"""Ejecuta la Lambda de SAM contra un servidor Moto local y desechable."""

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

import boto3
from botocore.config import Config

from .aws_adapters import DynamoDBDocumentRepository

ROOT = Path(__file__).resolve().parents[1]
REGION = "us-east-1"
BUCKET = "papertrail-sam-demo"
TABLE = "papertrail-sam-records"
SAMPLE_TEXT = b"Documento ficticio para probar PaperTrail con Moto y SAM."


def _find_executable(name: str, local_path: Path) -> str:
    found = shutil.which(name)
    if found:
        return found
    if local_path.is_file():
        return str(local_path)
    raise FileNotFoundError(
        f"No se encuentra {name}. Instala la herramienta o revisa {local_path}."
    )


def _available_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def _wait_for_moto(endpoint: str, process: subprocess.Popen) -> None:
    client = boto3.client(
        "s3",
        region_name=REGION,
        endpoint_url=endpoint,
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
        aws_session_token="testing",
        config=Config(connect_timeout=1, read_timeout=1, retries={"max_attempts": 1}),
    )
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("El servidor Moto terminó antes de aceptar conexiones.")
        try:
            client.list_buckets()
            return
        except Exception:
            time.sleep(0.25)
    raise TimeoutError("Moto no respondió en el tiempo esperado.")


def _create_table(dynamodb):
    return dynamodb.create_table(
        TableName=TABLE,
        KeySchema=[{"AttributeName": "event_id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "event_id", "AttributeType": "S"},
            {"AttributeName": "sha256", "AttributeType": "S"},
            {"AttributeName": "history_partition", "AttributeType": "S"},
            {"AttributeName": "history_sort_key", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "ContentHashIndex",
                "KeySchema": [{"AttributeName": "sha256", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "HistoryIndex",
                "KeySchema": [
                    {"AttributeName": "history_partition", "KeyType": "HASH"},
                    {"AttributeName": "history_sort_key", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
        BillingMode="PAY_PER_REQUEST",
    )


def _event(bucket: str, key: str, version_id: str) -> dict:
    from urllib.parse import quote_plus

    return {
        "eventSource": "aws:s3",
        "eventName": "ObjectCreated:Put",
        "s3": {
            "bucket": {"name": bucket},
            "object": {
                "key": quote_plus(key, safe="/"),
                "versionId": version_id,
                "sequencer": "00000000000000000001",
            },
        },
    }


def _seed_services(endpoint: str) -> list[dict]:
    credentials = {
        "region_name": REGION,
        "endpoint_url": endpoint,
        "aws_access_key_id": "testing",
        "aws_secret_access_key": "testing",
        "aws_session_token": "testing",
    }
    s3 = boto3.client("s3", **credentials)
    s3.create_bucket(Bucket=BUCKET)
    s3.put_bucket_versioning(
        Bucket=BUCKET,
        VersioningConfiguration={"Status": "Enabled"},
    )
    uploads = [
        ("incoming/nota.txt", SAMPLE_TEXT),
        ("incoming/copia.txt", SAMPLE_TEXT),
        ("incoming/rechazado.csv", b"tipo no permitido"),
    ]
    events = []
    for key, body in uploads:
        uploaded = s3.put_object(Bucket=BUCKET, Key=key, Body=body)
        events.append(_event(BUCKET, key, uploaded["VersionId"]))

    dynamodb = boto3.resource("dynamodb", **credentials)
    table = _create_table(dynamodb)
    table.get_item(Key={"event_id": "connectivity-check"})
    return events


def _sam_path() -> str:
    windows_path = ROOT / ".sam-cli" / "Scripts" / "sam.exe"
    unix_path = ROOT / ".sam-cli" / "bin" / "sam"
    local_path = windows_path if os.name == "nt" else unix_path
    return _find_executable("sam", local_path)


def main() -> int:
    moto_path = ROOT / ".venv" / "Scripts" / "moto_server.exe"
    if os.name != "nt":
        moto_path = ROOT / ".venv" / "bin" / "moto_server"
    moto_executable = _find_executable("moto_server", moto_path)
    sam_executable = _sam_path()
    port = _available_port()
    local_endpoint = f"http://127.0.0.1:{port}"
    template_text = (ROOT / "template.yaml").read_text(encoding="utf-8")
    deploy_default = "PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS: 'false'"
    if template_text.count(deploy_default) != 1:
        raise RuntimeError("No se pudo preparar la plantilla temporal en modo seguro.")
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".yaml",
        prefix=".sam-local-",
        dir=ROOT,
        delete=False,
    ) as local_template:
        local_template.write(
            template_text.replace(
                deploy_default,
                "PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS: 'true'",
            )
        )
        local_template_path = Path(local_template.name)

    # Docker Desktop reaches a host service through host.docker.internal.
    lambda_endpoint = f"http://host.docker.internal:{port}"
    server = None
    try:
        server = subprocess.Popen(
            [moto_executable, "-H", "0.0.0.0", "-p", str(port)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        _wait_for_moto(local_endpoint, server)
        events = _seed_services(local_endpoint)
        with tempfile.TemporaryDirectory(prefix="papertrail-sam-") as temporary:
            temp_path = Path(temporary)
            event_path = temp_path / "s3-event.json"
            env_path = temp_path / "env.json"
            event_path.write_text(json.dumps({"Records": events}), encoding="utf-8")
            env_path.write_text(
                json.dumps(
                    {
                        "Parameters": {
                            "PAPERTRAIL_TABLE_NAME": TABLE,
                            "PAPERTRAIL_S3_ENDPOINT_URL": lambda_endpoint,
                            "PAPERTRAIL_DYNAMODB_ENDPOINT_URL": lambda_endpoint,
                            "PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS": "true",
                            "PAPERTRAIL_MAX_SIZE_BYTES": "10485760",
                            "AWS_DEFAULT_REGION": REGION,
                            "AWS_ACCESS_KEY_ID": "testing",
                            "AWS_SECRET_ACCESS_KEY": "testing",
                            "AWS_SESSION_TOKEN": "testing",
                            "AWS_SECURITY_TOKEN": "testing",
                        }
                    }
                ),
                encoding="utf-8",
            )
            environment = os.environ.copy()
            environment["SAM_CLI_TELEMETRY"] = "0"
            result = subprocess.run(
                [
                    sam_executable,
                    "local",
                    "invoke",
                    "PaperTrailFunction",
                    "--template-file",
                    str(local_template_path),
                    "--event",
                    str(event_path),
                    "--env-vars",
                    str(env_path),
                ],
                cwd=ROOT,
                env=environment,
                check=False,
                timeout=240,
            )
            if result.returncode != 0:
                return result.returncode

        repository_resource = boto3.resource(
            "dynamodb",
            region_name=REGION,
            endpoint_url=local_endpoint,
            aws_access_key_id="testing",
            aws_secret_access_key="testing",
            aws_session_token="testing",
        )
        repository = DynamoDBDocumentRepository(TABLE, repository_resource)
        records = repository.list_history()
        statuses = sorted(record.status.value for record in records)
        expected = ["DUPLICATE", "PROCESSED", "REJECTED"]
        if statuses != expected:
            raise RuntimeError(
                f"Resultado inesperado en DynamoDB simulado: {statuses}; esperado {expected}."
            )
        print("\nResultado comprobado en DynamoDB simulado:")
        for record in sorted(records, key=lambda item: item.name):
            print(f"[{record.status.value}] {record.name}")
        print("Flujo Lambda en Docker completado sin usar AWS real.")
        return 0
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
        local_template_path.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())

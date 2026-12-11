"""Entrada Lambda para notificaciones de objetos creados en S3."""

import hashlib
import os
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.parse import unquote_plus

from .aws_adapters import DynamoDBDocumentRepository, S3DocumentStore
from .documents import DEFAULT_MAX_SIZE_BYTES, DocumentValidationError
from .models import DocumentStatus
from .processing import process_document


def lambda_handler(
    event: dict,
    _context: object,
    *,
    s3_store: S3DocumentStore | None = None,
    repository: DynamoDBDocumentRepository | None = None,
    max_size_bytes: int | None = None,
) -> dict:
    """Procesa registros S3; un replay retorna su resultado ya guardado."""
    records = event.get("Records")
    if not isinstance(records, list):
        raise ValueError("El evento debe incluir una lista Records.")
    if not records:
        return {"processed": 0, "results": []}

    if s3_store is None or repository is None:
        s3_store, repository = _create_adapters(s3_store, repository)
    size_limit = (
        int(os.environ.get("PAPERTRAIL_MAX_SIZE_BYTES", DEFAULT_MAX_SIZE_BYTES))
        if max_size_bytes is None
        else max_size_bytes
    )
    if size_limit <= 0:
        raise ValueError("El tamaño máximo debe ser mayor que cero.")

    results = []
    for event_record in records:
        bucket, key, version_id, sequencer = _read_s3_record(event_record)
        if not key.startswith("incoming/"):
            results.append({"key": key, "status": "IGNORED", "replayed": False})
            continue

        event_id = _event_id(bucket, key, version_id, sequencer)
        previous = repository.get_by_event_id(event_id)
        if previous is not None:
            results.append(_result(previous, replayed=True))
            continue

        object_name = PurePosixPath(key).name or "document"
        extension = PurePosixPath(object_name).suffix.lower()
        local_name = f"document{extension}"
        with TemporaryDirectory(prefix="papertrail-") as temporary_directory:
            local_path = Path(temporary_directory) / local_name
            try:
                s3_store.download_to_path(
                    bucket,
                    key,
                    local_path,
                    max_size_bytes=size_limit,
                    version_id=version_id,
                )
            except DocumentValidationError as error:
                result = repository.record_attempt(
                    event_id=event_id,
                    name=object_name,
                    extension=extension,
                    status=DocumentStatus.REJECTED,
                    message=str(error),
                )
            else:
                result = process_document(
                    local_path,
                    repository,
                    max_size_bytes=size_limit,
                    event_id=event_id,
                    document_name=object_name,
                )
        results.append(_result(result, replayed=False))
    return {"processed": len(results), "results": results}


def _read_s3_record(record: dict) -> tuple[str, str, str | None, str | None]:
    if record.get("eventSource") != "aws:s3":
        raise ValueError("Solo se aceptan eventos aws:s3.")
    if not str(record.get("eventName", "")).startswith("ObjectCreated:"):
        raise ValueError("Solo se aceptan eventos de creación de objetos S3.")
    try:
        bucket = record["s3"]["bucket"]["name"]
        object_record = record["s3"]["object"]
        key = unquote_plus(object_record["key"])
    except (KeyError, TypeError) as error:
        raise ValueError("El registro S3 no contiene bucket y objeto válidos.") from error
    return bucket, key, object_record.get("versionId"), object_record.get("sequencer")


def _event_id(bucket: str, key: str, version_id: str | None, sequencer: str | None) -> str:
    token = version_id if version_id and version_id != "null" else sequencer
    if not token:
        raise ValueError("El evento S3 necesita versionId o sequencer para deduplicarse.")
    event_identity = f"{bucket}\0{key}\0{token}".encode("utf-8")
    return hashlib.sha256(event_identity).hexdigest()


def _result(record, *, replayed: bool) -> dict:
    result = {
        "event_id": str(record.id),
        "name": record.name,
        "status": record.status.value,
        "replayed": replayed,
    }
    if record.message:
        result["message"] = record.message
    return result


def _create_adapters(s3_store, repository):
    s3_endpoint = os.environ.get("PAPERTRAIL_S3_ENDPOINT_URL") or None
    dynamodb_endpoint = os.environ.get("PAPERTRAIL_DYNAMODB_ENDPOINT_URL") or None
    if os.environ.get("PAPERTRAIL_REQUIRE_LOCAL_ENDPOINTS", "false").lower() == "true":
        if not s3_endpoint or not dynamodb_endpoint:
            raise ValueError(
                "El modo local requiere endpoints explícitos para S3 y DynamoDB."
            )
    region = (
        os.environ.get("AWS_REGION")
        or os.environ.get("AWS_DEFAULT_REGION")
        or "us-east-1"
    )
    if s3_store is None:
        s3_store = S3DocumentStore(
            region_name=region,
            endpoint_url=s3_endpoint,
        )
    if repository is None:
        table_name = os.environ.get("PAPERTRAIL_TABLE_NAME")
        if not table_name:
            raise ValueError("Falta configurar PAPERTRAIL_TABLE_NAME.")
        repository = DynamoDBDocumentRepository(
            table_name,
            region_name=region,
            endpoint_url=dynamodb_endpoint,
        )
    return s3_store, repository

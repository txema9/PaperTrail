"""Adaptadores AWS SDK para probar almacenamiento localmente con Moto."""

from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError
import os
import time

from .documents import DocumentValidationError
from .models import DocumentCategory, DocumentRecord, DocumentStatus


class S3DocumentStore:
    """Descarga objetos S3 a una ruta local tras validar su tamaño anunciado."""

    def __init__(
        self,
        client=None,
        *,
        region_name: str | None = None,
        endpoint_url: str | None = None,
    ):
        self.client = client or boto3.client(
            "s3", region_name=region_name, endpoint_url=endpoint_url
        )

    def download_to_path(
        self,
        bucket: str,
        key: str,
        destination: str | Path,
        *,
        max_size_bytes: int,
        version_id: str | None = None,
    ) -> Path:
        if max_size_bytes <= 0:
            raise ValueError("El tamaño máximo debe ser mayor que cero.")
        head_options = {"Bucket": bucket, "Key": key}
        if version_id and version_id != "null":
            head_options["VersionId"] = version_id
        response = self.client.head_object(**head_options)
        size_bytes = response["ContentLength"]
        if size_bytes > max_size_bytes:
            raise DocumentValidationError(
                f"El archivo supera el límite de {max_size_bytes} bytes."
            )

        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with NamedTemporaryFile(
                dir=target.parent,
                prefix=".papertrail-",
                suffix=target.suffix,
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
            download_options = (
                {"VersionId": version_id}
                if version_id and version_id != "null"
                else None
            )
            self.client.download_file(
                bucket,
                key,
                str(temporary_path),
                ExtraArgs=download_options,
            )
            last_modified = response.get("LastModified")
            if last_modified is not None:
                os.utime(temporary_path, (time.time(), last_modified.timestamp()))
            temporary_path.replace(target)
        except Exception:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            raise
        return target


class DynamoDBDocumentRepository:
    """Guarda registros por evento y consulta hash e historial mediante índices."""

    HISTORY_PARTITION = "PAPERTRAIL"
    CONTENT_HASH_INDEX = "ContentHashIndex"
    HISTORY_INDEX = "HistoryIndex"

    def __init__(
        self,
        table_name: str,
        resource=None,
        *,
        region_name: str | None = None,
        endpoint_url: str | None = None,
    ):
        dynamodb = resource or boto3.resource(
            "dynamodb", region_name=region_name, endpoint_url=endpoint_url
        )
        self.table = dynamodb.Table(table_name)

    def get_by_event_id(self, event_id: str) -> DocumentRecord | None:
        response = self.table.get_item(Key={"event_id": event_id}, ConsistentRead=True)
        item = response.get("Item")
        return _record_from_item(item) if item else None

    def record_attempt(
        self,
        *,
        event_id: str | None = None,
        name: str,
        extension: str,
        status: DocumentStatus,
        size_bytes: int | None = None,
        modified_at_utc: datetime | None = None,
        sha256: str | None = None,
        category: DocumentCategory | None = None,
        message: str | None = None,
    ) -> DocumentRecord:
        if not event_id:
            raise ValueError("El identificador del evento no puede estar vacío.")
        created_at = datetime.now(timezone.utc)
        item = {
            "event_id": event_id,
            "name": name,
            "extension": extension,
            "size_bytes": size_bytes,
            "modified_at_utc": _to_iso(modified_at_utc),
            "category": category.value if category else None,
            "status": status.value,
            "message": message,
            "created_at_utc": _to_iso(created_at),
            "history_partition": self.HISTORY_PARTITION,
            "history_sort_key": f"{_to_iso(created_at)}#{event_id}",
        }
        if sha256 is not None:
            item["sha256"] = sha256
        try:
            self.table.put_item(
                Item=item,
                ConditionExpression="attribute_not_exists(event_id)",
            )
        except ClientError as error:
            if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            previous = self.get_by_event_id(event_id)
            if previous is None:
                raise
            return previous
        return _record_from_item(item)

    def find_processed_by_sha256(self, sha256: str) -> DocumentRecord | None:
        response = self.table.query(
            IndexName=self.CONTENT_HASH_INDEX,
            KeyConditionExpression=Key("sha256").eq(sha256),
            FilterExpression=Attr("status").eq(DocumentStatus.PROCESSED.value),
            ScanIndexForward=True,
        )
        records = response.get("Items", [])
        return _record_from_item(records[0]) if records else None

    def list_history(
        self,
        *,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
    ) -> list[DocumentRecord]:
        if limit <= 0:
            raise ValueError("El límite de resultados debe ser mayor que cero.")
        key_condition = Key("history_partition").eq(self.HISTORY_PARTITION)
        start = _to_iso(since)
        end = _to_iso(until)
        if start is not None and end is not None:
            key_condition &= Key("history_sort_key").between(f"{start}#", f"{end}#\uffff")
        elif start is not None:
            key_condition &= Key("history_sort_key").gte(f"{start}#")
        elif end is not None:
            key_condition &= Key("history_sort_key").lte(f"{end}#\uffff")
        response = self.table.query(
            IndexName=self.HISTORY_INDEX,
            KeyConditionExpression=key_condition,
            Limit=limit,
            ScanIndexForward=False,
        )
        return [_record_from_item(item) for item in response.get("Items", [])]


def _to_iso(value: datetime | None) -> str | None:
    return value.astimezone(timezone.utc).isoformat() if value is not None else None


def _record_from_item(item: dict) -> DocumentRecord:
    modified = item.get("modified_at_utc")
    category = item.get("category")
    return DocumentRecord(
        id=item["event_id"],
        name=item["name"],
        extension=item["extension"],
        size_bytes=int(item["size_bytes"]) if item.get("size_bytes") is not None else None,
        modified_at_utc=datetime.fromisoformat(modified) if modified else None,
        sha256=item.get("sha256"),
        category=DocumentCategory(category) if category else None,
        status=DocumentStatus(item["status"]),
        message=item.get("message"),
        created_at_utc=datetime.fromisoformat(item["created_at_utc"]),
    )

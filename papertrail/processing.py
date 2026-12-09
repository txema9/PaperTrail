"""Orquestación del procesamiento local de un documento."""

from datetime import datetime, timezone
from pathlib import Path

from .documents import DocumentValidationError, inspect_document
from .models import DocumentRecord, DocumentStatus
from .repository import SQLiteDocumentRepository


def process_document(
    file_path: str | Path,
    repository: SQLiteDocumentRepository,
    *,
    max_size_bytes: int | None = None,
) -> DocumentRecord:
    """Inspecciona, deduplica y registra el resultado sin guardar el archivo."""
    path = Path(file_path)
    options = {} if max_size_bytes is None else {"max_size_bytes": max_size_bytes}
    try:
        metadata = inspect_document(path, **options)
    except DocumentValidationError as error:
        try:
            stat = path.stat()
            size_bytes = stat.st_size
            modified_at = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
        except OSError:
            size_bytes = None
            modified_at = None
        return repository.record_attempt(
            name=path.name,
            extension=path.suffix.lower(),
            size_bytes=size_bytes,
            modified_at_utc=modified_at,
            status=DocumentStatus.REJECTED,
            message=str(error),
        )

    previous = repository.find_processed_by_sha256(metadata.sha256)
    if previous is not None:
        return repository.record_attempt(
            name=metadata.name,
            extension=metadata.extension,
            size_bytes=metadata.size_bytes,
            modified_at_utc=metadata.modified_at_utc,
            sha256=metadata.sha256,
            category=metadata.category,
            status=DocumentStatus.DUPLICATE,
            message=f"Contenido ya registrado en el intento {previous.id}.",
        )
    return repository.record_attempt(
        name=metadata.name,
        extension=metadata.extension,
        size_bytes=metadata.size_bytes,
        modified_at_utc=metadata.modified_at_utc,
        sha256=metadata.sha256,
        category=metadata.category,
        status=DocumentStatus.PROCESSED,
    )

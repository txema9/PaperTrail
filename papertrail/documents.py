"""Validación y extracción local de metadatos documentales."""

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from .models import DocumentCategory, DocumentMetadata

DEFAULT_MAX_SIZE_BYTES = 10 * 1024 * 1024
_HASH_CHUNK_SIZE = 64 * 1024
_CATEGORY_BY_EXTENSION = {
    ".pdf": DocumentCategory.PDF,
    ".txt": DocumentCategory.TEXT,
    ".md": DocumentCategory.MARKDOWN,
}


class DocumentValidationError(ValueError):
    """El archivo no cumple las condiciones de entrada de PaperTrail."""


def inspect_document(
    file_path: str | Path,
    *,
    max_size_bytes: int = DEFAULT_MAX_SIZE_BYTES,
) -> DocumentMetadata:
    """Valida un archivo y devuelve metadatos sin guardar su contenido."""
    if max_size_bytes <= 0:
        raise ValueError("El tamaño máximo debe ser mayor que cero.")

    path = Path(file_path)
    if not path.exists():
        raise DocumentValidationError("El archivo no existe.")
    if not path.is_file():
        raise DocumentValidationError("La ruta no apunta a un archivo.")

    extension = path.suffix.lower()
    category = _CATEGORY_BY_EXTENSION.get(extension)
    if category is None:
        raise DocumentValidationError(
            "Tipo de archivo no permitido. Usa PDF, TXT o Markdown (.md)."
        )

    try:
        stat = path.stat()
        if stat.st_size > max_size_bytes:
            raise DocumentValidationError(
                f"El archivo supera el límite de {max_size_bytes} bytes."
            )

        digest = hashlib.sha256()
        # Leer por bloques mantiene el uso de memoria estable incluso con límites mayores.
        with path.open("rb") as document:
            for chunk in iter(lambda: document.read(_HASH_CHUNK_SIZE), b""):
                digest.update(chunk)
    except OSError as error:
        raise DocumentValidationError("No se pudo leer el archivo.") from error

    modified_at_utc = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
    return DocumentMetadata(
        name=path.name,
        extension=extension,
        size_bytes=stat.st_size,
        modified_at_utc=modified_at_utc,
        sha256=digest.hexdigest(),
        category=category,
    )
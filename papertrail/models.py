"""Tipos del dominio documental."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class DocumentCategory(StrEnum):
    """Categorías iniciales, determinadas únicamente por la extensión."""

    PDF = "pdf"
    TEXT = "text"
    MARKDOWN = "markdown"


class DocumentStatus(StrEnum):
    """Resultado de un intento local de procesamiento."""

    PROCESSED = "PROCESSED"
    DUPLICATE = "DUPLICATE"
    REJECTED = "REJECTED"


@dataclass(frozen=True, slots=True)
class DocumentMetadata:
    """Metadatos calculados para un archivo aceptado."""

    name: str
    extension: str
    size_bytes: int
    modified_at_utc: datetime
    sha256: str
    category: DocumentCategory


@dataclass(frozen=True, slots=True)
class DocumentRecord:
    """Una fila del historial; los metadatos pueden faltar si se rechazó pronto."""

    id: int | str
    name: str
    extension: str
    size_bytes: int | None
    modified_at_utc: datetime | None
    sha256: str | None
    category: DocumentCategory | None
    status: DocumentStatus
    message: str | None
    created_at_utc: datetime

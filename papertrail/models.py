"""Tipos del dominio documental."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class DocumentCategory(StrEnum):
    """Categorías iniciales, determinadas únicamente por la extensión."""

    PDF = "pdf"
    TEXT = "text"
    MARKDOWN = "markdown"


@dataclass(frozen=True, slots=True)
class DocumentMetadata:
    """Metadatos calculados para un archivo aceptado."""

    name: str
    extension: str
    size_bytes: int
    modified_at_utc: datetime
    sha256: str
    category: DocumentCategory
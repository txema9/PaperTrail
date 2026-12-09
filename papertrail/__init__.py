"""Núcleo local de PaperTrail."""

from .documents import DocumentValidationError, inspect_document
from .models import DocumentCategory, DocumentMetadata, DocumentRecord, DocumentStatus
from .processing import process_document
from .repository import SQLiteDocumentRepository

__all__ = [
    "DocumentCategory",
    "DocumentMetadata",
    "DocumentRecord",
    "DocumentStatus",
    "DocumentValidationError",
    "SQLiteDocumentRepository",
    "inspect_document",
    "process_document",
]

"""Núcleo local de PaperTrail."""

from .documents import DocumentValidationError, inspect_document
from .models import DocumentCategory, DocumentMetadata

__all__ = ["DocumentCategory", "DocumentMetadata", "DocumentValidationError", "inspect_document"]
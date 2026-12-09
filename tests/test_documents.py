import hashlib
from datetime import timezone

import pytest

from papertrail import DocumentCategory, DocumentValidationError, inspect_document


def test_inspect_document_returns_metadata_and_hash(tmp_path):
    content = b"PaperTrail demo\n"
    file_path = tmp_path / "nota.TXT"
    file_path.write_bytes(content)

    result = inspect_document(file_path)

    assert result.name == "nota.TXT"
    assert result.extension == ".txt"
    assert result.size_bytes == len(content)
    assert result.sha256 == hashlib.sha256(content).hexdigest()
    assert result.category is DocumentCategory.TEXT
    assert result.modified_at_utc.tzinfo is timezone.utc


@pytest.mark.parametrize(
    ("name", "category"),
    [
        ("informe.PDF", DocumentCategory.PDF),
        ("nota.txt", DocumentCategory.TEXT),
        ("guia.MD", DocumentCategory.MARKDOWN),
    ],
)
def test_category_is_determined_case_insensitively(tmp_path, name, category):
    file_path = tmp_path / name
    file_path.write_bytes(b"contenido")

    assert inspect_document(file_path).category is category


def test_rejects_unsupported_extension(tmp_path):
    file_path = tmp_path / "programa.exe"
    file_path.write_bytes(b"contenido")

    with pytest.raises(DocumentValidationError, match="no permitido"):
        inspect_document(file_path)


def test_rejects_file_over_configured_size(tmp_path):
    file_path = tmp_path / "nota.txt"
    file_path.write_bytes(b"12345")

    with pytest.raises(DocumentValidationError, match="supera el límite"):
        inspect_document(file_path, max_size_bytes=4)


def test_accepts_file_at_configured_size(tmp_path):
    file_path = tmp_path / "nota.txt"
    file_path.write_bytes(b"1234")

    assert inspect_document(file_path, max_size_bytes=4).size_bytes == 4


def test_rejects_missing_file(tmp_path):
    with pytest.raises(DocumentValidationError, match="no existe"):
        inspect_document(tmp_path / "ausente.md")


def test_rejects_directory(tmp_path):
    with pytest.raises(DocumentValidationError, match="no apunta a un archivo"):
        inspect_document(tmp_path)


def test_rejects_non_positive_size_limit(tmp_path):
    file_path = tmp_path / "nota.md"
    file_path.write_text("x", encoding="utf-8")

    with pytest.raises(ValueError, match="mayor que cero"):
        inspect_document(file_path, max_size_bytes=0)


def test_hashes_files_larger_than_one_read_block(tmp_path):
    content = b"x" * (128 * 1024 + 17)
    file_path = tmp_path / "grande.md"
    file_path.write_bytes(content)

    assert inspect_document(file_path).sha256 == hashlib.sha256(content).hexdigest()
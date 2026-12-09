from datetime import datetime, timedelta, timezone

from papertrail import (
    DocumentCategory,
    DocumentStatus,
    SQLiteDocumentRepository,
    process_document,
)


def test_process_records_metadata_and_detects_duplicate(tmp_path):
    database = SQLiteDocumentRepository(tmp_path / "history.sqlite3")
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("mismo contenido", encoding="utf-8")
    second.write_text("mismo contenido", encoding="utf-8")

    initial = process_document(first, database)
    duplicate = process_document(second, database)

    assert initial.status is DocumentStatus.PROCESSED
    assert initial.category is DocumentCategory.TEXT
    assert duplicate.status is DocumentStatus.DUPLICATE
    assert duplicate.sha256 == initial.sha256
    assert str(initial.id) in duplicate.message
    assert [row.status for row in database.list_history()] == [
        DocumentStatus.DUPLICATE,
        DocumentStatus.PROCESSED,
    ]


def test_rejected_attempt_is_saved_without_document_content(tmp_path):
    database = SQLiteDocumentRepository(tmp_path / "history.sqlite3")
    file_path = tmp_path / "program.exe"
    file_path.write_text("private payload", encoding="utf-8")

    record = process_document(file_path, database)

    assert record.status is DocumentStatus.REJECTED
    assert "no permitido" in record.message
    assert record.sha256 is None
    assert database.list_history()[0] == record
    assert "private payload" not in str(database.list_history())


def test_missing_file_is_recorded_in_history(tmp_path):
    database = SQLiteDocumentRepository(tmp_path / "history.sqlite3")

    record = process_document(tmp_path / "missing.md", database)

    assert record.status is DocumentStatus.REJECTED
    assert record.size_bytes is None
    assert record.modified_at_utc is None
    assert database.list_history()[0].message == "El archivo no existe."


def test_history_can_be_filtered_by_utc_time_and_limit(tmp_path):
    database = SQLiteDocumentRepository(tmp_path / "history.sqlite3")
    now = datetime.now(timezone.utc)
    old = database.record_attempt(
        name="old.txt", extension=".txt", status=DocumentStatus.REJECTED,
    )
    recent = database.record_attempt(
        name="recent.txt", extension=".txt", status=DocumentStatus.PROCESSED,
    )

    rows = database.list_history(since=now - timedelta(seconds=1), limit=1)

    assert old.id != recent.id
    assert [row.id for row in rows] == [recent.id]


def test_history_rejects_non_positive_limit(tmp_path):
    database = SQLiteDocumentRepository(tmp_path / "history.sqlite3")

    try:
        database.list_history(limit=0)
    except ValueError as error:
        assert "mayor que cero" in str(error)
    else:
        raise AssertionError("Se esperaba ValueError")

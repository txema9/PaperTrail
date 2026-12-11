"""Persistencia local del historial documental."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .models import DocumentCategory, DocumentRecord, DocumentStatus


class SQLiteDocumentRepository:
    """Guarda cada intento y permite consultar el historial por fecha."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS document_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    size_bytes INTEGER,
                    modified_at_utc TEXT,
                    sha256 TEXT,
                    category TEXT,
                    status TEXT NOT NULL,
                    message TEXT,
                    created_at_utc TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_attempts_hash_status "
                "ON document_attempts (sha256, status)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_attempts_created "
                "ON document_attempts (created_at_utc)"
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def find_processed_by_sha256(self, sha256: str) -> DocumentRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                """SELECT * FROM document_attempts
                   WHERE sha256 = ? AND status = ? ORDER BY id LIMIT 1""",
                (sha256, DocumentStatus.PROCESSED.value),
            ).fetchone()
        return self._to_record(row) if row else None

    def record_attempt(
        self,
        *,
        name: str,
        extension: str,
        status: DocumentStatus,
        event_id: str | None = None,
        size_bytes: int | None = None,
        modified_at_utc: datetime | None = None,
        sha256: str | None = None,
        category: DocumentCategory | None = None,
        message: str | None = None,
    ) -> DocumentRecord:
        created_at = datetime.now(timezone.utc)
        with self._connect() as connection:
            cursor = connection.execute(
                """INSERT INTO document_attempts
                   (name, extension, size_bytes, modified_at_utc, sha256,
                    category, status, message, created_at_utc)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    name,
                    extension,
                    size_bytes,
                    _to_iso(modified_at_utc),
                    sha256,
                    category.value if category else None,
                    status.value,
                    message,
                    _to_iso(created_at),
                ),
            )
            record_id = cursor.lastrowid
        return DocumentRecord(
            id=record_id,
            name=name,
            extension=extension,
            size_bytes=size_bytes,
            modified_at_utc=modified_at_utc,
            sha256=sha256,
            category=category,
            status=status,
            message=message,
            created_at_utc=created_at,
        )

    def list_history(
        self,
        *,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
    ) -> list[DocumentRecord]:
        if limit <= 0:
            raise ValueError("El límite de resultados debe ser mayor que cero.")
        conditions: list[str] = []
        values: list[object] = []
        if since is not None:
            conditions.append("created_at_utc >= ?")
            values.append(_to_iso(since))
        if until is not None:
            conditions.append("created_at_utc <= ?")
            values.append(_to_iso(until))
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        # Los valores usan parámetros; solo la cláusula fija se compone aquí.
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM document_attempts {where} "
                "ORDER BY created_at_utc DESC, id DESC LIMIT ?",
                (*values, limit),
            ).fetchall()
        return [self._to_record(row) for row in rows]

    @staticmethod
    def _to_record(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            id=row["id"],
            name=row["name"],
            extension=row["extension"],
            size_bytes=row["size_bytes"],
            modified_at_utc=_from_iso(row["modified_at_utc"]),
            sha256=row["sha256"],
            category=DocumentCategory(row["category"]) if row["category"] else None,
            status=DocumentStatus(row["status"]),
            message=row["message"],
            created_at_utc=_from_iso(row["created_at_utc"]),
        )


def _to_iso(value: datetime | None) -> str | None:
    return value.astimezone(timezone.utc).isoformat() if value is not None else None


def _from_iso(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value is not None else None

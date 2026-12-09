"""Interfaz de terminal para el flujo local de PaperTrail."""

import argparse
import sqlite3
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Sequence

from .models import DocumentRecord
from .processing import process_document
from .repository import SQLiteDocumentRepository

DEFAULT_DATABASE = Path("data/papertrail.sqlite3")


def _date_bound(value: str, *, end_of_day: bool = False) -> datetime:
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as error:
        raise argparse.ArgumentTypeError("Usa el formato de fecha AAAA-MM-DD.") from error
    bound = time.max if end_of_day else time.min
    return datetime.combine(parsed, bound, tzinfo=timezone.utc)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="papertrail",
        description="Procesa documentos locales y consulta su historial SQLite.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    process = commands.add_parser("process", help="Procesa los archivos de una carpeta.")
    process.add_argument("folder", type=Path, help="Carpeta de entrada (no recursiva).")
    process.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    process.add_argument("--max-size-bytes", type=int, default=None)

    history = commands.add_parser("history", help="Muestra intentos guardados.")
    history.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    history.add_argument("--since", type=lambda value: _date_bound(value))
    history.add_argument("--until", type=lambda value: _date_bound(value, end_of_day=True))
    history.add_argument("--limit", type=int, default=20)
    return parser


def _print_record(record: DocumentRecord) -> None:
    category = record.category.value if record.category else "—"
    size = f"{record.size_bytes} B" if record.size_bytes is not None else "—"
    print(f"[{record.status.value}] {record.name} | {category} | {size}")
    if record.sha256:
        print(f"  SHA-256: {record.sha256}")
    if record.message:
        print(f"  Motivo: {record.message}")


def _process_folder(args: argparse.Namespace) -> int:
    if not args.folder.exists() or not args.folder.is_dir():
        print(f"No existe la carpeta de entrada: {args.folder}", file=sys.stderr)
        return 2
    files = sorted(path for path in args.folder.iterdir() if path.is_file())
    if not files:
        print(f"No hay archivos para procesar en {args.folder}.")
        return 0

    repository = SQLiteDocumentRepository(args.database)
    counts: dict[str, int] = {}
    for path in files:
        options = {} if args.max_size_bytes is None else {
            "max_size_bytes": args.max_size_bytes
        }
        record = process_document(path, repository, **options)
        _print_record(record)
        counts[record.status.value] = counts.get(record.status.value, 0) + 1
    summary = ", ".join(f"{status}: {count}" for status, count in sorted(counts.items()))
    print(f"Intentos registrados: {len(files)} ({summary})")
    print(f"Base de datos: {args.database}")
    return 0


def _show_history(args: argparse.Namespace) -> int:
    repository = SQLiteDocumentRepository(args.database)
    records = repository.list_history(
        since=args.since,
        until=args.until,
        limit=args.limit,
    )
    if not records:
        print("No hay intentos en ese intervalo.")
        return 0
    for record in records:
        timestamp = record.created_at_utc.astimezone(timezone.utc).isoformat()
        print(f"#{record.id} {timestamp} [{record.status.value}] {record.name}")
        if record.message:
            print(f"  Motivo: {record.message}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "history" and args.limit <= 0:
        parser.error("--limit debe ser mayor que cero.")
    try:
        if args.command == "process":
            return _process_folder(args)
        return _show_history(args)
    except (OSError, sqlite3.Error, ValueError) as error:
        print(f"Error de PaperTrail: {error}", file=sys.stderr)
        return 2

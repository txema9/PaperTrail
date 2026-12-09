from papertrail.cli import main


def test_process_command_shows_success_duplicate_and_rejection(tmp_path, capsys):
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    (incoming / "nota.txt").write_text("igual", encoding="utf-8")
    (incoming / "nota-copia.txt").write_text("igual", encoding="utf-8")
    (incoming / "manual.md").write_text("# Manual", encoding="utf-8")
    (incoming / "bloqueado.exe").write_text("sin contenido ejecutable", encoding="utf-8")
    database = tmp_path / "history.sqlite3"

    exit_code = main(["process", str(incoming), "--database", str(database)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "PROCESSED" in output
    assert "DUPLICATE" in output
    assert "REJECTED" in output
    assert "Intentos registrados: 4" in output


def test_history_command_displays_saved_attempts(tmp_path, capsys):
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    (incoming / "nota.txt").write_text("contenido", encoding="utf-8")
    database = tmp_path / "history.sqlite3"
    main(["process", str(incoming), "--database", str(database)])
    capsys.readouterr()

    exit_code = main(
        [
            "history",
            "--database",
            str(database),
            "--since",
            "2000-01-01",
            "--until",
            "2099-12-31",
            "--limit",
            "5",
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "[PROCESSED] nota.txt" in output


def test_process_command_reports_missing_folder(tmp_path, capsys):
    exit_code = main(["process", str(tmp_path / "absent")])

    assert exit_code == 2
    assert "No existe la carpeta" in capsys.readouterr().err

"""Phase 2 CLI tests for folder compare."""

from __future__ import annotations

from pathlib import Path

from compare_tool.app.cli import main

FIXTURES = Path(__file__).parent / "fixtures" / "folders"


def test_cli_folder_compare_reports_statuses(capsys):
    code = main([str(FIXTURES / "left"), str(FIXTURES / "right")])
    captured = capsys.readouterr()
    assert code == 1
    assert "notes.txt" in captured.out
    assert "different" in captured.out
    assert "left only" in captured.out
    assert "right only" in captured.out


def test_cli_folder_differences_filter(capsys):
    code = main(
        [str(FIXTURES / "left"), str(FIXTURES / "right"), "--differences"]
    )
    captured = capsys.readouterr()
    assert code == 1
    assert "same.txt" not in captured.out
    assert "notes.txt" in captured.out


def test_cli_missing_folder(capsys):
    code = main([str(FIXTURES / "missing"), str(FIXTURES / "right")])
    captured = capsys.readouterr()
    assert code == 2
    assert "Path not found" in captured.err or "folder" in captured.err.lower()

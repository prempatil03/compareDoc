"""Phase 1 CLI tests."""

from __future__ import annotations

from pathlib import Path

from compare_tool.app.cli import main

FIXTURES = Path(__file__).parent / "fixtures" / "text"


def test_cli_reports_differences(capsys):
    code = main([str(FIXTURES / "left_sample.txt"), str(FIXTURES / "right_sample.txt")])
    captured = capsys.readouterr()
    assert code == 1
    assert "differences: 2" in captured.out
    assert "This is the left file." in captured.out
    assert "This is the right file." in captured.out


def test_cli_identical_files_exit_zero(capsys):
    code = main([str(FIXTURES / "left_sample.txt"), str(FIXTURES / "left_sample.txt")])
    captured = capsys.readouterr()
    assert code == 0
    assert "differences: 0" in captured.out


def test_cli_paste_text(capsys):
    code = main(["--left-text", "one\ntwo", "--right-text", "one\nTWO"])
    captured = capsys.readouterr()
    assert code == 1
    assert "differences: 1" in captured.out


def test_cli_missing_file(capsys):
    code = main([str(FIXTURES / "missing.txt"), str(FIXTURES / "left_sample.txt")])
    captured = capsys.readouterr()
    assert code == 2
    assert "Path not found" in captured.err


def test_cli_binary_file(capsys):
    code = main(
        [str(FIXTURES / "binary_sample.bin"), str(FIXTURES / "left_sample.txt")]
    )
    captured = capsys.readouterr()
    assert code == 2
    assert "Binary file" in captured.err

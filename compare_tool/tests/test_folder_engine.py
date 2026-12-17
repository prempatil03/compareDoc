"""Phase 2 tests for the folder engine."""

from __future__ import annotations

from pathlib import Path

import pytest

from compare_tool.engines.folder import FolderEngine, difference_count
from compare_tool.sources.local import JobCancelled, JobControl, ReadError

FIXTURES = Path(__file__).parent / "fixtures" / "folders"


def _by_path(entries):
    return {entry.relative_path: entry for entry in entries}


def test_fixture_folders_report_every_status():
    entries = FolderEngine().compare(FIXTURES / "left", FIXTURES / "right")
    found = _by_path(entries)
    assert found["same.txt"].status == "same"
    assert found["notes.txt"].status == "different"
    assert found["sub/only_left.txt"].status == "left_only"
    assert found["sub/only_right.txt"].status == "right_only"
    assert found["sub"].status == "same"
    assert difference_count(entries) >= 3


def test_identical_folders_have_no_differences(tmp_path: Path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "a.txt").write_text("same\n", encoding="utf-8")
    (right / "a.txt").write_text("same\n", encoding="utf-8")
    entries = FolderEngine().compare(left, right)
    assert difference_count(entries) == 0
    assert entries[0].status == "same"


def test_same_size_different_bytes_are_different(tmp_path: Path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "data.bin").write_bytes(b"abcd")
    (right / "data.bin").write_bytes(b"abce")
    entries = FolderEngine().compare(left, right)
    assert _by_path(entries)["data.bin"].status == "different"


def test_empty_directories_are_listed(tmp_path: Path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "empty").mkdir()
    (right / "other").mkdir()
    found = _by_path(FolderEngine().compare(left, right))
    assert found["empty"].status == "left_only"
    assert found["other"].status == "right_only"


def test_missing_folder_is_an_error(tmp_path: Path):
    with pytest.raises(ReadError, match="Path not found"):
        FolderEngine().compare(tmp_path / "missing", tmp_path)


def test_cancel_stops_compare(tmp_path: Path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "a.txt").write_text("a", encoding="utf-8")
    (right / "a.txt").write_text("a", encoding="utf-8")
    control = JobControl()
    control.cancel()
    with pytest.raises(JobCancelled):
        FolderEngine().compare(left, right, control=control)


def test_progress_reports_each_path(tmp_path: Path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "a.txt").write_text("a", encoding="utf-8")
    (right / "a.txt").write_text("b", encoding="utf-8")
    seen: list[str] = []

    def progress(current: int, total: int, label: str) -> None:
        seen.append(label)
        assert current <= total

    FolderEngine().compare(left, right, control=JobControl(progress=progress))
    assert "a.txt" in seen


def test_quick_mode_same_size_and_mtime_is_same(tmp_path: Path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    left_file = left / "a.txt"
    right_file = right / "a.txt"
    left_file.write_text("aaaa", encoding="utf-8")
    right_file.write_text("bbbb", encoding="utf-8")
    mtime = left_file.stat().st_mtime
    import os

    os.utime(right_file, (mtime, mtime))
    os.utime(left_file, (mtime, mtime))
    # Same size + same mtime: quick mode may call them same even if bytes differ.
    entries = FolderEngine().compare(left, right, quick=True)
    assert _by_path(entries)["a.txt"].status == "same"
    # Full mode still hashes and sees the difference.
    full = FolderEngine().compare(left, right, quick=False)
    assert _by_path(full)["a.txt"].status == "different"

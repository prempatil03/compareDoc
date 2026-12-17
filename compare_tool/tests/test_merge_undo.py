"""Phase 4 tests for piece merge, undo stack, backup, and HTML escape."""

from __future__ import annotations

from pathlib import Path

from compare_tool.app.ui.align import rows_from_changes
from compare_tool.core.backup import backup_file, restore_backup
from compare_tool.core.merge import apply_left_hunk_to_right
from compare_tool.core.rules import Rules
from compare_tool.core.undo import UndoEntry, UndoStack
from compare_tool.engines.text import TextEngine, difference_count
from compare_tool.reports.html import write_text_report


def test_take_changed_hunk_updates_right_only():
    left = ["Hello", "left", "same"]
    right = ["Hello", "right", "same"]
    changes = TextEngine().compare(left, right, Rules())
    changed = next(change for change in changes if change.kind == "changed")
    merged = apply_left_hunk_to_right(right, changed)
    assert merged == ["Hello", "left", "same"]
    assert difference_count(TextEngine().compare(left, merged, Rules())) == 0


def test_take_removed_hunk_inserts_left_lines():
    left = ["a", "gone", "b"]
    right = ["a", "b"]
    changes = TextEngine().compare(left, right, Rules())
    removed = next(change for change in changes if change.kind == "removed")
    merged = apply_left_hunk_to_right(right, removed)
    assert merged == ["a", "gone", "b"]


def test_undo_stack_walks_back_one_step():
    stack = UndoStack()
    stack.push(UndoEntry(kind="take", right_lines=["one"], after_lines=["two"]))
    stack.push(UndoEntry(kind="take", right_lines=["two"], after_lines=["three"]))
    first = stack.pop_undo()
    assert first is not None
    assert first.after_lines == ["three"]
    second = stack.pop_undo()
    assert second is not None
    assert second.after_lines == ["two"]
    assert stack.can_undo() is False


def test_backup_and_restore(tmp_path: Path):
    target = tmp_path / "right.txt"
    target.write_text("old\n", encoding="utf-8")
    backup = backup_file(target)
    target.write_text("new\n", encoding="utf-8")
    restore_backup(target, backup, created=False)
    assert target.read_text(encoding="utf-8") == "old\n"


def test_html_report_escapes_script(tmp_path: Path):
    changes = TextEngine().compare(["<script>alert(1)</script>"], ["safe"], Rules())
    rows = rows_from_changes(changes)
    report = tmp_path / "report.html"
    write_text_report(report, "left", "right", rows)
    html = report.read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html

"""Phase 3 UI flow: paste compare and folder compare without a visible desktop."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from compare_tool.app.ui.main_window import MainWindow

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _wait_until(qapp, predicate, timeout_ms: int = 4000) -> None:
    elapsed = 0
    while elapsed < timeout_ms:
        qapp.processEvents()
        if predicate():
            return
        qapp.processEvents()
        elapsed += 50
        QApplication.instance().thread().msleep(50)
    raise AssertionError("Timed out waiting for UI compare")


def test_paste_text_compare_fills_table(qapp):
    window = MainWindow()
    window.show_text()
    view = window.text_view
    view.left_paste.setPlainText("alpha\nbeta")
    view.right_paste.setPlainText("alpha\ngamma")
    view.start_compare()
    _wait_until(qapp, lambda: view.stack.currentIndex() == 1 and view.table.rowCount() > 0)
    kinds = [view.table.item(row, 0).text() for row in range(view.table.rowCount())]
    assert "~" in kinds
    assert "difference" in view.info.text().lower() or "differences" in view.info.text()
    window.close()


def test_folder_compare_and_filter(qapp):
    window = MainWindow()
    window.show_folder()
    view = window.folder_view
    view.set_paths(str(FIXTURES / "folders" / "left"), str(FIXTURES / "folders" / "right"))
    view.start_compare()
    _wait_until(qapp, lambda: len(view.entries) > 0)
    names = [view.table.item(row, 0).text() for row in range(view.table.rowCount())]
    assert "notes.txt" in names
    view.filter_box.setCurrentText("Differences")
    qapp.processEvents()
    filtered = [view.table.item(row, 0).text() for row in range(view.table.rowCount())]
    assert "same.txt" not in filtered
    assert "notes.txt" in filtered
    window.close()


def test_take_then_undo_restores_right_side(qapp):
    window = MainWindow()
    window.show_text()
    view = window.text_view
    view.left_paste.setPlainText("alpha\nleft")
    view.right_paste.setPlainText("alpha\nright")
    view.start_compare()
    _wait_until(qapp, lambda: view.stack.currentIndex() == 1 and view.table.rowCount() > 0)
    view.take_current()
    assert view.right_lines == ["alpha", "left"]
    view.undo_last()
    assert view.right_lines == ["alpha", "right"]
    window.close()


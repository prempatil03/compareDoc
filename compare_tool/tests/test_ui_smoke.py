"""Phase 3 smoke test: main window constructs with Qt."""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from compare_tool.app.ui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    return app


def test_main_window_opens(qapp):
    window = MainWindow()
    assert window.windowTitle() == "compareDoc"
    window.show_text()
    window.show_folder()
    window.show_home()
    window.close()

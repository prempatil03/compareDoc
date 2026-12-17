"""Main window: Home, Text compare, Folder compare."""

from __future__ import annotations

import json

from PySide6.QtCore import QSettings
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QStackedWidget,
)

from compare_tool import __version__
from compare_tool.app.ui.folder_compare import FolderCompareView
from compare_tool.app.ui.fonts import ui_font
from compare_tool.app.ui.home import HomeView
from compare_tool.app.ui.text_compare import TextCompareView
from compare_tool.app.ui.theme import stylesheet


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("compareDoc")
        self.resize(1100, 700)
        self.settings = QSettings("compareDoc", "compareDoc")
        self.theme = self.settings.value("theme", "light")

        self.stack = QStackedWidget()
        self.home = HomeView()
        self.text_view = TextCompareView()
        self.folder_view = FolderCompareView()
        self.stack.addWidget(self.home)
        self.stack.addWidget(self.text_view)
        self.stack.addWidget(self.folder_view)
        self.setCentralWidget(self.stack)

        self.progress = QProgressBar()
        self.progress.setMaximumWidth(180)
        self.progress.setVisible(False)
        self.statusBar().addPermanentWidget(self.progress)
        self.statusBar().showMessage("Ready")

        self.home.compare_files.connect(self.show_text)
        self.home.compare_folders.connect(self.show_folder)
        self.home.open_recent.connect(self._open_recent)
        self.text_view.status_changed.connect(self.statusBar().showMessage)
        self.folder_view.status_changed.connect(self.statusBar().showMessage)
        self.text_view.compared.connect(lambda left, right: self._remember("files", left, right))
        self.folder_view.compared.connect(
            lambda left, right: self._remember("folders", left, right)
        )
        self.folder_view.open_text.connect(self._open_text_pair)
        self.folder_view.progress_changed.connect(self._on_progress)
        self.text_view.busy_changed.connect(self._on_text_busy)

        self._build_menu()
        self._build_shortcuts()
        self.apply_theme(str(self.theme))
        self._reload_recent()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        home_action = QAction("Home", self)
        files_action = QAction("Compare files", self)
        folders_action = QAction("Compare folders", self)
        exit_action = QAction("Exit", self)
        home_action.triggered.connect(self.show_home)
        files_action.triggered.connect(self.show_text)
        folders_action.triggered.connect(self.show_folder)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(home_action)
        file_menu.addAction(files_action)
        file_menu.addAction(folders_action)
        file_menu.addSeparator()
        file_menu.addAction(exit_action)

        view_menu = self.menuBar().addMenu("View")
        light_action = QAction("Light theme", self)
        dark_action = QAction("Dark theme", self)
        light_action.triggered.connect(lambda: self.apply_theme("light"))
        dark_action.triggered.connect(lambda: self.apply_theme("dark"))
        view_menu.addAction(light_action)
        view_menu.addAction(dark_action)

        help_menu = self.menuBar().addMenu("Help")
        about_action = QAction("About", self)
        about_action.triggered.connect(self._about)
        help_menu.addAction(about_action)

    def _build_shortcuts(self) -> None:
        compare_action = QAction(self)
        compare_action.setShortcut(QKeySequence("F5"))
        compare_action.triggered.connect(self._compare_current)
        prev_action = QAction(self)
        prev_action.setShortcut(QKeySequence("F7"))
        prev_action.triggered.connect(self.text_view.goto_prev)
        next_action = QAction(self)
        next_action.setShortcut(QKeySequence("F8"))
        next_action.triggered.connect(self.text_view.goto_next)
        open_action = QAction(self)
        open_action.setShortcut(QKeySequence("Ctrl+O"))
        open_action.triggered.connect(self._open_current)
        copy_action = QAction(self)
        copy_action.setShortcut(QKeySequence.Copy)
        copy_action.triggered.connect(self._copy_current)
        undo_action = QAction(self)
        undo_action.setShortcut(QKeySequence.Undo)
        undo_action.triggered.connect(self.text_view.undo_last)
        redo_action = QAction(self)
        redo_action.setShortcut(QKeySequence.Redo)
        redo_action.triggered.connect(self.text_view.redo_last)
        take_action = QAction(self)
        take_action.setShortcut(QKeySequence("Ctrl+Right"))
        take_action.triggered.connect(self.text_view.take_current)
        for action in (
            compare_action,
            prev_action,
            next_action,
            open_action,
            copy_action,
            undo_action,
            redo_action,
            take_action,
        ):
            self.addAction(action)

    def apply_theme(self, theme: str) -> None:
        self.theme = theme
        self.settings.setValue("theme", theme)
        self.setStyleSheet(stylesheet(theme))
        self.home.set_theme(theme)
        self.text_view.set_theme(theme)
        self.folder_view.set_theme(theme)

    def show_home(self) -> None:
        self.stack.setCurrentWidget(self.home)
        self.statusBar().showMessage("Ready")

    def show_text(self) -> None:
        self.stack.setCurrentWidget(self.text_view)

    def show_folder(self) -> None:
        self.stack.setCurrentWidget(self.folder_view)

    def _compare_current(self) -> None:
        current = self.stack.currentWidget()
        if current is self.text_view:
            self.text_view.start_compare()
        elif current is self.folder_view:
            self.folder_view.start_compare()

    def _open_current(self) -> None:
        current = self.stack.currentWidget()
        if current is self.folder_view:
            self.folder_view.open_browse()
        else:
            self.show_text()
            self.text_view.open_browse()

    def _copy_current(self) -> None:
        if self.stack.currentWidget() is self.text_view:
            self.text_view.copy_selection()

    def _open_text_pair(self, left: str, right: str) -> None:
        self.show_text()
        self.text_view.set_paths(left, right)
        if left or right:
            self.text_view.start_compare()

    def _open_recent(self, kind: str, left: str, right: str) -> None:
        if kind == "folders":
            self.show_folder()
            self.folder_view.set_paths(left, right)
            self.folder_view.start_compare()
        else:
            self.show_text()
            if left != "paste":
                self.text_view.left_path.setText(left)
            if right != "paste":
                self.text_view.right_path.setText(right)
            self.text_view.set_paths(
                "" if left == "paste" else left,
                "" if right == "paste" else right,
            )
            self.text_view.start_compare()

    def _remember(self, kind: str, left: str, right: str) -> None:
        items = self._recent_items()
        entry = (kind, left, right)
        items = [item for item in items if item != entry]
        items.insert(0, entry)
        self.settings.setValue("recent", json.dumps(items[:12]))
        self._reload_recent()

    def _recent_items(self) -> list[tuple[str, str, str]]:
        raw = self.settings.value("recent", "[]")
        try:
            data = json.loads(raw) if isinstance(raw, str) else []
        except json.JSONDecodeError:
            data = []
        items = []
        for row in data:
            if isinstance(row, (list, tuple)) and len(row) == 3:
                items.append((str(row[0]), str(row[1]), str(row[2])))
        return items

    def _reload_recent(self) -> None:
        self.home.set_recent(self._recent_items())

    def _on_progress(self, current: int, total: int) -> None:
        self.progress.setVisible(True)
        self.progress.setMaximum(max(total, 1))
        self.progress.setValue(current)
        if current >= total:
            self.progress.setVisible(False)

    def _on_text_busy(self, busy: bool) -> None:
        self.progress.setVisible(busy)
        if busy:
            self.progress.setMaximum(0)
        else:
            self.progress.setMaximum(1)
            self.progress.setVisible(False)

    def _about(self) -> None:
        QMessageBox.information(
            self,
            "About compareDoc",
            f"compareDoc {__version__}\nOffline file and folder compare.\n"
            "Take copies a left difference into the right side.\n"
            "Undo reverses one step. Save writes only after confirm and backup.",
        )


def run() -> int:
    app = QApplication.instance() or QApplication([])
    app.setFont(ui_font(11))
    window = MainWindow()
    window.show()
    return app.exec()

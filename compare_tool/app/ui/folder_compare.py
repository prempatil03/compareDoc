"""Folder compare view: status table and drill-down into text compare."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from compare_tool.app.ui.theme import row_background
from compare_tool.app.ui.worker import FolderCompareWorker, start_worker
from compare_tool.core.applog import log_error
from compare_tool.core.models import FolderEntry
from compare_tool.engines.folder import difference_count
from compare_tool.reports.html import write_folder_report
from compare_tool.sources.local import JobControl, ReadError


def format_size(size: int | None) -> str:
    if size is None:
        return ""
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


class FolderCompareView(QWidget):
    status_changed = Signal(str)
    compared = Signal(str, str)
    open_text = Signal(str, str)
    progress_changed = Signal(int, int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.theme = "light"
        self.entries: list[FolderEntry] = []
        self._thread = None
        self._worker = None
        self._control: JobControl | None = None

        title = QLabel("Folder compare")
        title.setObjectName("Section")
        hint = QLabel("Choose two folders, then Compare. Double-click a file to open text compare.")
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        self._title = title
        self._hint = hint

        self.compare_btn = QPushButton("Compare")
        self.compare_btn.setObjectName("Primary")
        self.cancel_btn = QPushButton("Cancel")
        self.export_btn = QPushButton("Export")
        self.cancel_btn.setEnabled(False)
        self.export_btn.setEnabled(False)
        self.filter_box = QComboBox()
        self.filter_box.addItems(["All", "Differences"])
        self.quick_box = QCheckBox("Quick mode")
        self.compare_btn.clicked.connect(self.start_compare)
        self.cancel_btn.clicked.connect(self.cancel_compare)
        self.export_btn.clicked.connect(self.export_html)
        self.filter_box.currentTextChanged.connect(self._fill_table)

        toolbar = QHBoxLayout()
        toolbar.addWidget(self.compare_btn)
        toolbar.addWidget(self.cancel_btn)
        toolbar.addWidget(self.export_btn)
        toolbar.addWidget(QLabel("Show:"))
        toolbar.addWidget(self.filter_box)
        toolbar.addWidget(self.quick_box)
        toolbar.addStretch()

        self.left_path = QLineEdit()
        self.right_path = QLineEdit()
        left_browse = QPushButton("Browse")
        right_browse = QPushButton("Browse")
        left_browse.clicked.connect(lambda: self._browse("left"))
        right_browse.clicked.connect(lambda: self._browse("right"))

        paths = QHBoxLayout()
        paths.addWidget(QLabel("Left folder:"))
        paths.addWidget(self.left_path)
        paths.addWidget(left_browse)
        paths.addWidget(QLabel("Right folder:"))
        paths.addWidget(self.right_path)
        paths.addWidget(right_browse)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Status", "Left size", "Right size"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.cellDoubleClicked.connect(self._open_row)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)

        self.info = QLabel("Ready")
        self.info.setObjectName("Hint")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        layout.addWidget(self._title)
        layout.addWidget(self._hint)
        layout.addLayout(toolbar)
        layout.addLayout(paths)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.info)

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        if self.entries:
            self._fill_table()

    def set_paths(self, left: str, right: str) -> None:
        self.left_path.setText(left)
        self.right_path.setText(right)

    def open_browse(self) -> None:
        self._browse("left")

    def start_compare(self) -> None:
        left = self.left_path.text().strip()
        right = self.right_path.text().strip()
        try:
            self._require_folder(left, "left")
            self._require_folder(right, "right")
        except ReadError as exc:
            QMessageBox.warning(self, "Cannot compare", str(exc))
            return

        self._control = JobControl()
        self._worker = FolderCompareWorker(
            left, right, self._control, quick=self.quick_box.isChecked()
        )
        self._thread = start_worker(self._worker)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.cancelled.connect(self._on_cancelled)
        self._worker.progress.connect(self._on_progress)
        self.compare_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.status_changed.emit("Comparing folders…")

    def cancel_compare(self) -> None:
        if self._control is not None:
            self._control.cancel()

    def _browse(self, side: str) -> None:
        path = QFileDialog.getExistingDirectory(self, f"Choose {side} folder")
        if not path:
            return
        if side == "left":
            self.left_path.setText(path)
        else:
            self.right_path.setText(path)

    def _require_folder(self, path: str, side: str) -> None:
        if not path:
            raise ReadError(f"Choose a {side} folder.")
        folder = Path(path)
        if not folder.exists():
            raise ReadError(f"Path not found: {path}")
        if not folder.is_dir():
            raise ReadError(f"Path is not a folder: {path}")

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.progress_changed.emit(current, total)
        self.status_changed.emit(f"{current}/{total}  {label}")

    def _on_finished(self, entries: list[FolderEntry]) -> None:
        self.compare_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.entries = entries
        self._fill_table()
        count = difference_count(entries)
        self.info.setText(f"{count} differences  |  Ready")
        self.export_btn.setEnabled(True)
        self.status_changed.emit(self.info.text())
        self.compared.emit(self.left_path.text().strip(), self.right_path.text().strip())

    def _on_failed(self, message: str) -> None:
        self.compare_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        log_error(message)
        QMessageBox.warning(self, "Compare failed", message)
        self.status_changed.emit("Ready")

    def _on_cancelled(self) -> None:
        self.compare_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.status_changed.emit("Cancelled")

    def _fill_table(self) -> None:
        show_diff_only = self.filter_box.currentText() == "Differences"
        visible = [
            entry
            for entry in self.entries
            if not show_diff_only or entry.status != "same"
        ]
        self.table.setRowCount(len(visible))
        for row, entry in enumerate(visible):
            status = entry.status.replace("_", " ")
            values = [
                entry.relative_path,
                status,
                format_size(entry.left_size),
                format_size(entry.right_size),
            ]
            kind = {
                "same": "equal",
                "different": "changed",
                "left_only": "removed",
                "right_only": "added",
                "error": "changed",
            }.get(entry.status, "equal")
            background = row_background(self.theme, kind)
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.UserRole, entry.relative_path)
                if background:
                    item.setBackground(QColor(background))
                self.table.setItem(row, column, item)

    def _open_row(self, row: int, _column: int) -> None:
        item = self.table.item(row, 0)
        if item is None:
            return
        relative = item.data(Qt.UserRole)
        left_root = Path(self.left_path.text().strip())
        right_root = Path(self.right_path.text().strip())
        left_file = left_root / relative
        right_file = right_root / relative
        if left_file.is_dir() or right_file.is_dir():
            return
        if not left_file.exists() and not right_file.exists():
            QMessageBox.information(self, "Open", "Neither side has this file.")
            return
        self.open_text.emit(
            str(left_file) if left_file.exists() else "",
            str(right_file) if right_file.exists() else "",
        )

    def export_html(self) -> None:
        if not self.entries:
            return
        path, _filter = QFileDialog.getSaveFileName(
            self, "Export HTML report", "folder-report.html", "HTML (*.html)"
        )
        if not path:
            return
        write_folder_report(
            path,
            self.left_path.text().strip(),
            self.right_path.text().strip(),
            self.entries,
        )
        self.status_changed.emit(f"Exported {path}")

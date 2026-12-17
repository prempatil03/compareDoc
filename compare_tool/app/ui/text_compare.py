"""Text compare view: files and/or pasted text, piece merge, and undo."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from compare_tool.app.ui.align import DiffRow, difference_row_indexes, rows_from_changes
from compare_tool.app.ui.fonts import mono_font
from compare_tool.app.ui.theme import row_background
from compare_tool.app.ui.worker import TextCompareWorker, start_worker
from compare_tool.core.applog import log_error
from compare_tool.core.backup import backup_file, restore_backup
from compare_tool.core.merge import apply_left_hunk_to_right
from compare_tool.core.models import Change, Source
from compare_tool.core.rules import Rules
from compare_tool.core.undo import UndoEntry, UndoStack
from compare_tool.engines.text import TextEngine, difference_count
from compare_tool.reports.html import write_text_report
from compare_tool.sources.local import JobControl, ReadError, load_text


class TextCompareView(QWidget):
    status_changed = Signal(str)
    compared = Signal(str, str)
    busy_changed = Signal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.theme = "light"
        self.rows: list[DiffRow] = []
        self.changes: list[Change] = []
        self.diff_indexes: list[int] = []
        self.diff_cursor = -1
        self.left_lines: list[str] = []
        self.right_lines: list[str] = []
        self.right_newline = "\n"
        self.undo_stack = UndoStack()
        self._thread = None
        self._worker = None
        self._control: JobControl | None = None

        title = QLabel("Text compare")
        title.setObjectName("Section")
        hint = QLabel(
            "Browse files or paste text. After Compare, Take copies the current left difference into the right side. Undo reverses one step."
        )
        hint.setObjectName("Hint")
        hint.setWordWrap(True)

        self.compare_btn = QPushButton("Compare")
        self.compare_btn.setObjectName("Primary")
        self.prev_btn = QPushButton("Prev")
        self.next_btn = QPushButton("Next")
        self.take_btn = QPushButton("Take →")
        self.undo_btn = QPushButton("Undo")
        self.redo_btn = QPushButton("Redo")
        self.save_btn = QPushButton("Save")
        self.export_btn = QPushButton("Export")
        self.edit_btn = QPushButton("Edit / Paste")
        self.rules_btn = QPushButton("Rules")
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.take_btn.setEnabled(False)
        self.undo_btn.setEnabled(False)
        self.redo_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.export_btn.setEnabled(False)

        self.compare_btn.clicked.connect(self.start_compare)
        self.prev_btn.clicked.connect(self.goto_prev)
        self.next_btn.clicked.connect(self.goto_next)
        self.take_btn.clicked.connect(self.take_current)
        self.undo_btn.clicked.connect(self.undo_last)
        self.redo_btn.clicked.connect(self.redo_last)
        self.save_btn.clicked.connect(self.save_right)
        self.export_btn.clicked.connect(self.export_html)
        self.edit_btn.clicked.connect(self.show_editor)
        self.rules_btn.clicked.connect(self._rules_stub)
        self.cancel_btn.clicked.connect(self.cancel_compare)

        toolbar = QHBoxLayout()
        for button in (
            self.compare_btn,
            self.prev_btn,
            self.next_btn,
            self.take_btn,
            self.undo_btn,
            self.redo_btn,
            self.save_btn,
            self.export_btn,
            self.edit_btn,
            self.rules_btn,
            self.cancel_btn,
        ):
            toolbar.addWidget(button)
        toolbar.addStretch()

        self.left_path = QLineEdit()
        self.right_path = QLineEdit()
        self.left_path.setPlaceholderText("Left file path, or leave empty and paste text")
        self.right_path.setPlaceholderText("Right file path, or leave empty and paste text")
        left_browse = QPushButton("Browse")
        right_browse = QPushButton("Browse")
        left_browse.clicked.connect(lambda: self._browse("left"))
        right_browse.clicked.connect(lambda: self._browse("right"))

        paths = QHBoxLayout()
        paths.addWidget(QLabel("Left"))
        paths.addWidget(self.left_path, 1)
        paths.addWidget(left_browse)
        paths.addSpacing(12)
        paths.addWidget(QLabel("Right"))
        paths.addWidget(self.right_path, 1)
        paths.addWidget(right_browse)

        mono = mono_font()
        self.left_paste = QPlainTextEdit()
        self.right_paste = QPlainTextEdit()
        self.left_paste.setFont(mono)
        self.right_paste.setFont(mono)
        self.left_paste.setPlaceholderText("Paste or type left text")
        self.right_paste.setPlaceholderText("Paste or type right text")

        paste_split = QSplitter()
        paste_split.addWidget(self.left_paste)
        paste_split.addWidget(self.right_paste)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Mark", "Left", "Text", "Right", "Text"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setFont(mono)
        self.table.setAlternatingRowColors(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Stretch)

        self.stack = QStackedWidget()
        self.stack.addWidget(paste_split)
        self.stack.addWidget(self.table)

        self.info = QLabel("Paste text or browse files, then Compare.")
        self.info.setObjectName("Hint")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addLayout(toolbar)
        layout.addLayout(paths)
        layout.addWidget(self.stack, 1)
        layout.addWidget(self.info)

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        if self.rows:
            self._fill_table()

    def set_paths(self, left: str, right: str) -> None:
        self.left_path.setText(left)
        self.right_path.setText(right)
        if left:
            self._load_path_into_paste("left")
        else:
            self.left_paste.clear()
        if right:
            self._load_path_into_paste("right")
        else:
            self.right_paste.clear()

    def open_browse(self) -> None:
        self._browse("left")

    def show_editor(self) -> None:
        self.stack.setCurrentIndex(0)

    def start_compare(self) -> None:
        try:
            left = self._source_for("left")
            right = self._source_for("right")
        except ReadError as exc:
            QMessageBox.warning(self, "Cannot compare", str(exc))
            return

        self._control = JobControl()
        self._worker = TextCompareWorker(left, right, self._control)
        self._thread = start_worker(self._worker)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.cancelled.connect(self._on_cancelled)
        self._set_busy(True)
        self.status_changed.emit("Comparing…")

    def cancel_compare(self) -> None:
        if self._control is not None:
            self._control.cancel()

    def goto_prev(self) -> None:
        if not self.diff_indexes:
            return
        self.diff_cursor = max(0, self.diff_cursor - 1)
        self._jump_to_diff()

    def goto_next(self) -> None:
        if not self.diff_indexes:
            return
        self.diff_cursor = min(len(self.diff_indexes) - 1, self.diff_cursor + 1)
        self._jump_to_diff()

    def take_current(self) -> None:
        change = self._current_change()
        if change is None or change.kind == "equal":
            QMessageBox.information(self, "Take", "Select a difference first.")
            return
        before = list(self.right_lines)
        self.right_lines = apply_left_hunk_to_right(self.right_lines, change)
        self.undo_stack.push(
            UndoEntry(kind="take", right_lines=before, after_lines=list(self.right_lines))
        )
        self.right_paste.setPlainText("\n".join(self.right_lines))
        self._refresh_from_memory()
        self._sync_undo_buttons()
        self.status_changed.emit("Took left difference into the right side.")

    def undo_last(self) -> None:
        entry = self.undo_stack.pop_undo()
        if entry is None:
            return
        if entry.kind == "take":
            self.right_lines = list(entry.right_lines)
            self.right_paste.setPlainText("\n".join(self.right_lines))
            self._refresh_from_memory()
            self.status_changed.emit("Undid last take.")
        elif entry.kind == "save" and entry.path:
            restore_backup(Path(entry.path), entry.backup_path, entry.created)
            self.status_changed.emit("Undid last save.")
        self._sync_undo_buttons()

    def redo_last(self) -> None:
        entry = self.undo_stack.pop_redo()
        if entry is None:
            return
        if entry.kind == "take":
            self.right_lines = list(entry.after_lines)
            self.right_paste.setPlainText("\n".join(self.right_lines))
            self._refresh_from_memory()
            self.status_changed.emit("Redid last take.")
        elif entry.kind == "save" and entry.path and entry.saved_text is not None:
            Path(entry.path).write_text(entry.saved_text, encoding="utf-8")
            self.status_changed.emit("Redid last save.")
        self._sync_undo_buttons()

    def save_right(self) -> None:
        path = self.right_path.text().strip()
        if not path:
            path, _filter = QFileDialog.getSaveFileName(self, "Save right side")
            if not path:
                return
            self.right_path.setText(path)
        target = Path(path)
        preview = "\n".join(self.right_lines[:12])
        if len(self.right_lines) > 12:
            preview += "\n…"
        answer = QMessageBox.question(
            self,
            "Save right side",
            f"Write the right side to:\n{target}\n\nPreview:\n{preview}\n\nA backup is made first if the file exists.",
        )
        if answer != QMessageBox.Yes:
            return
        created = not target.exists()
        try:
            backup = backup_file(target)
            text = self.right_newline.join(self.right_lines)
            if self.right_lines:
                text += self.right_newline
            target.write_text(text, encoding="utf-8")
        except OSError as exc:
            log_error(f"Save failed for {target}: {exc}")
            QMessageBox.warning(self, "Save failed", str(exc))
            return
        self.undo_stack.push(
            UndoEntry(
                kind="save",
                path=str(target),
                backup_path=backup,
                created=created,
                saved_text=text,
            )
        )
        self._sync_undo_buttons()
        self.status_changed.emit(f"Saved {target}")

    def export_html(self) -> None:
        if not self.rows:
            return
        path, _filter = QFileDialog.getSaveFileName(
            self, "Export HTML report", "compare-report.html", "HTML (*.html)"
        )
        if not path:
            return
        left = self.left_path.text().strip() or "paste"
        right = self.right_path.text().strip() or "paste"
        write_text_report(path, left, right, self.rows)
        self.status_changed.emit(f"Exported {path}")

    def copy_selection(self) -> None:
        if self.stack.currentIndex() == 0:
            edit = self.left_paste if self.left_paste.hasFocus() else self.right_paste
            edit.copy()
            return
        items = self.table.selectedItems()
        if not items:
            return
        QGuiApplication.clipboard().setText("\n".join(item.text() for item in items))

    def _browse(self, side: str) -> None:
        path, _filter = QFileDialog.getOpenFileName(self, f"Choose {side} file")
        if not path:
            return
        if side == "left":
            self.left_path.setText(path)
        else:
            self.right_path.setText(path)
        self._load_path_into_paste(side)
        self.show_editor()

    def _load_path_into_paste(self, side: str) -> None:
        path = self.left_path.text().strip() if side == "left" else self.right_path.text().strip()
        if not path:
            return
        try:
            doc = load_text(Source(kind="file", path=path))
        except ReadError:
            return
        text = "\n".join(doc.lines)
        if side == "left":
            self.left_paste.setPlainText(text)
        else:
            self.right_paste.setPlainText(text)

    def _source_for(self, side: str) -> Source:
        path = self.left_path.text().strip() if side == "left" else self.right_path.text().strip()
        paste = self.left_paste.toPlainText() if side == "left" else self.right_paste.toPlainText()
        if path and self.stack.currentIndex() == 1 and side == "right":
            return Source(kind="text_buffer", text="\n".join(self.right_lines), label=path)
        if path and self.stack.currentIndex() == 1 and side == "left":
            return Source(kind="text_buffer", text="\n".join(self.left_lines), label=path)
        if path:
            file_path = Path(path)
            if not file_path.exists():
                raise ReadError(f"Path not found: {path}")
            if file_path.is_dir():
                raise ReadError(f"Path is a folder, not a file: {path}")
            return Source(kind="file", path=path, label=path)
        return Source(kind="text_buffer", text=paste, label=f"{side} paste")

    def _on_finished(self, payload: dict) -> None:
        self._set_busy(False)
        left_doc = payload["left"]
        right_doc = payload["right"]
        self.left_lines = list(left_doc.lines)
        self.right_lines = list(right_doc.lines)
        self.right_newline = right_doc.newline or "\n"
        self.undo_stack.clear()
        self._apply_changes(payload["changes"])
        encoding = f"{left_doc.encoding} / {right_doc.encoding}"
        count = difference_count(payload["changes"])
        self.info.setText(f"{count} differences  |  {encoding}  |  Ready")
        self.status_changed.emit(self.info.text())
        left_label = left_doc.path or "paste"
        right_label = right_doc.path or "paste"
        self.compared.emit(left_label, right_label)
        self._sync_undo_buttons()
        if self.diff_indexes:
            self._jump_to_diff()

    def _refresh_from_memory(self) -> None:
        changes = TextEngine().compare(self.left_lines, self.right_lines, Rules())
        self._apply_changes(changes)
        count = difference_count(changes)
        self.info.setText(f"{count} differences  |  Right side updated in view")

    def _apply_changes(self, changes: list[Change]) -> None:
        self.changes = changes
        self.rows = rows_from_changes(changes)
        self.diff_indexes = difference_row_indexes(self.rows)
        self.diff_cursor = 0 if self.diff_indexes else -1
        self._fill_table()
        self.stack.setCurrentIndex(1)
        has_diff = bool(self.diff_indexes)
        self.take_btn.setEnabled(has_diff)
        self.save_btn.setEnabled(True)
        self.export_btn.setEnabled(True)

    def _current_change(self) -> Change | None:
        if not self.changes:
            return None
        row_index = self.table.currentRow()
        if row_index < 0 and self.diff_cursor >= 0:
            row_index = self.diff_indexes[self.diff_cursor]
        if row_index < 0:
            return None
        cursor = 0
        for change in self.changes:
            if change.kind == "equal":
                span = len(change.left)
            elif change.kind == "changed":
                span = max(len(change.pairs), 1)
            elif change.kind == "added":
                span = len(change.right)
            else:
                span = len(change.left)
            if span <= 0:
                continue
            if cursor <= row_index < cursor + span:
                return change
            cursor += span
        return None

    def _on_failed(self, message: str) -> None:
        self._set_busy(False)
        log_error(message)
        QMessageBox.warning(self, "Compare failed", message)
        self.status_changed.emit("Ready")

    def _on_cancelled(self) -> None:
        self._set_busy(False)
        self.status_changed.emit("Cancelled")

    def _fill_table(self) -> None:
        self.table.setRowCount(len(self.rows))
        for row_index, row in enumerate(self.rows):
            values = [
                row.marker,
                "" if row.left_no is None else str(row.left_no),
                row.left_text,
                "" if row.right_no is None else str(row.right_no),
                row.right_text,
            ]
            background = row_background(self.theme, row.kind)
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() | Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                if background:
                    item.setBackground(QColor(background))
                self.table.setItem(row_index, column, item)

    def _jump_to_diff(self) -> None:
        if self.diff_cursor < 0:
            return
        row = self.diff_indexes[self.diff_cursor]
        self.table.selectRow(row)
        self.table.scrollToItem(self.table.item(row, 0))
        self.status_changed.emit(
            f"Difference {self.diff_cursor + 1} of {len(self.diff_indexes)}"
        )

    def _set_busy(self, busy: bool) -> None:
        self.compare_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(busy)
        self.busy_changed.emit(busy)

    def _sync_undo_buttons(self) -> None:
        self.undo_btn.setEnabled(self.undo_stack.can_undo())
        self.redo_btn.setEnabled(self.undo_stack.can_redo())

    def _rules_stub(self) -> None:
        QMessageBox.information(
            self,
            "Rules",
            "Ignore rules (whitespace, case) arrive in version 2.",
        )

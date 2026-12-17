"""Background compare jobs so the window stays responsive."""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal

from compare_tool.core.models import Source
from compare_tool.core.rules import Rules
from compare_tool.engines.folder import FolderEngine
from compare_tool.engines.text import TextEngine
from compare_tool.sources.local import JobCancelled, JobControl, ReadError, load_text


class TextCompareWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, left: Source, right: Source, control: JobControl) -> None:
        super().__init__()
        self.left = left
        self.right = right
        self.control = control

    def run(self) -> None:
        try:
            self.control.check()
            left_doc = load_text(self.left)
            self.control.check()
            right_doc = load_text(self.right)
            self.control.check()
            changes = TextEngine().compare(left_doc.lines, right_doc.lines, Rules())
            self.finished.emit(
                {
                    "left": left_doc,
                    "right": right_doc,
                    "changes": changes,
                }
            )
        except JobCancelled:
            self.cancelled.emit()
        except ReadError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # noqa: BLE001 — surface unexpected errors in the UI
            self.failed.emit(str(exc))


class FolderCompareWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)
    cancelled = Signal()
    progress = Signal(int, int, str)

    def __init__(
        self,
        left: str,
        right: str,
        control: JobControl,
        quick: bool = False,
    ) -> None:
        super().__init__()
        self.left = left
        self.right = right
        self.control = control
        self.quick = quick
        self.control.progress = self._on_progress

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.progress.emit(current, total, label)

    def run(self) -> None:
        try:
            entries = FolderEngine().compare(
                self.left,
                self.right,
                Rules(),
                quick=self.quick,
                control=self.control,
            )
            self.finished.emit(entries)
        except JobCancelled:
            self.cancelled.emit()
        except ReadError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


def start_worker(worker: QObject) -> QThread:
    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)
    worker.failed.connect(thread.quit)
    worker.cancelled.connect(thread.quit)
    thread.start()
    return thread

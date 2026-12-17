"""Office-style undo stack for take / edit / save steps."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class UndoEntry:
    kind: str  # take | save
    right_lines: list[str] = field(default_factory=list)
    after_lines: list[str] = field(default_factory=list)
    path: str | None = None
    backup_path: str | None = None
    created: bool = False
    saved_text: str | None = None


class UndoStack:
    def __init__(self) -> None:
        self._undo: list[UndoEntry] = []
        self._redo: list[UndoEntry] = []

    def push(self, entry: UndoEntry) -> None:
        self._undo.append(entry)
        self._redo.clear()

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def pop_undo(self) -> UndoEntry | None:
        if not self._undo:
            return None
        entry = self._undo.pop()
        self._redo.append(entry)
        return entry

    def pop_redo(self) -> UndoEntry | None:
        if not self._redo:
            return None
        entry = self._redo.pop()
        self._undo.append(entry)
        return entry

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()

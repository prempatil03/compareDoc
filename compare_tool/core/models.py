"""Shared result types for engines, CLI, and UI."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, Sequence


@dataclass
class Source:
    """Where compare input comes from: file, folder, or pasted text."""

    kind: str  # file | folder | text_buffer
    path: str | None = None
    text: str | None = None
    label: str | None = None


@dataclass
class InlineSpan:
    """Character range inside one line (0-based, end exclusive)."""

    start: int
    end: int


@dataclass
class LinePair:
    """One aligned pair of changed lines with exact character spans."""

    left: str
    right: str
    left_spans: list[InlineSpan] = field(default_factory=list)
    right_spans: list[InlineSpan] = field(default_factory=list)


@dataclass
class Change:
    """One aligned text hunk: equal, added, removed, or changed."""

    kind: str  # equal, added, removed, changed
    left: list[str]
    right: list[str]
    left_start: int
    right_start: int
    pairs: list[LinePair] = field(default_factory=list)


@dataclass
class FolderEntry:
    """One relative path from a folder compare."""

    relative_path: str
    status: str  # same, different, left_only, right_only, error
    left_size: int | None = None
    right_size: int | None = None
    message: str | None = None


@dataclass
class WriteAction:
    """A disk write that Undo can reverse from backup."""

    path: str
    backup_path: str | None = None
    created: bool = False


class Engine(Protocol):
    def compare(self, left: Sequence[str], right: Sequence[str], rules) -> list[Change]:
        ...

"""Folder compare engine.

Lists both sides, matches by relative path, then compares size and hash.
Quick mode may trust size and modified time. No UI imports.
"""

from __future__ import annotations

from pathlib import Path

from compare_tool.core.models import FolderEntry
from compare_tool.core.rules import Rules
from compare_tool.sources.local import (
    JobControl,
    PathInfo,
    ReadError,
    file_sha256,
    list_tree,
)


class FolderEngine:
    def compare(
        self,
        left: str | Path,
        right: str | Path,
        rules: Rules | None = None,
        *,
        quick: bool = False,
        control: JobControl | None = None,
    ) -> list[FolderEntry]:
        del rules  # Ignore rules apply in V2; kept so engines share a compare shape.
        control = control or JobControl()
        left_root = Path(left)
        right_root = Path(right)
        _require_folder(left_root, "left")
        _require_folder(right_root, "right")

        left_items = list_tree(left_root, control)
        right_items = list_tree(right_root, control)
        paths = sorted(set(left_items) | set(right_items))
        total = len(paths)
        entries: list[FolderEntry] = []

        for index, relative in enumerate(paths, start=1):
            control.check()
            control.report(index, total, relative)
            entries.append(
                _compare_path(
                    relative,
                    left_items.get(relative),
                    right_items.get(relative),
                    quick=quick,
                    control=control,
                )
            )
        return entries


def difference_count(entries: list[FolderEntry]) -> int:
    return sum(1 for entry in entries if entry.status != "same")


def _require_folder(path: Path, side: str) -> None:
    if not path.exists():
        raise ReadError(f"Path not found ({side}): {path}")
    if not path.is_dir():
        raise ReadError(f"Path is not a folder ({side}): {path}")


def _compare_path(
    relative: str,
    left: PathInfo | None,
    right: PathInfo | None,
    *,
    quick: bool,
    control: JobControl,
) -> FolderEntry:
    if left is None and right is not None:
        return FolderEntry(
            relative_path=relative,
            status="right_only",
            right_size=right.size,
        )
    if right is None and left is not None:
        return FolderEntry(
            relative_path=relative,
            status="left_only",
            left_size=left.size,
        )
    assert left is not None and right is not None

    if left.error or right.error:
        return FolderEntry(
            relative_path=relative,
            status="error",
            left_size=left.size,
            right_size=right.size,
            message=left.error or right.error,
        )

    if left.is_dir != right.is_dir:
        return FolderEntry(
            relative_path=relative,
            status="different",
            left_size=left.size,
            right_size=right.size,
            message="One side is a folder and the other is a file.",
        )

    if left.is_dir and right.is_dir:
        return FolderEntry(relative_path=relative, status="same")

    if left.size != right.size:
        return FolderEntry(
            relative_path=relative,
            status="different",
            left_size=left.size,
            right_size=right.size,
        )

    if quick and left.mtime is not None and right.mtime is not None:
        if left.mtime == right.mtime:
            return FolderEntry(
                relative_path=relative,
                status="same",
                left_size=left.size,
                right_size=right.size,
            )

    try:
        left_hash = file_sha256(left.abs_path, control=control)
        right_hash = file_sha256(right.abs_path, control=control)
    except OSError as exc:
        return FolderEntry(
            relative_path=relative,
            status="error",
            left_size=left.size,
            right_size=right.size,
            message=f"Cannot hash: {exc}",
        )

    status = "same" if left_hash == right_hash else "different"
    return FolderEntry(
        relative_path=relative,
        status=status,
        left_size=left.size,
        right_size=right.size,
    )

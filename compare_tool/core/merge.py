"""Apply one left-side difference onto the right-side lines."""

from __future__ import annotations

from compare_tool.core.models import Change


def apply_left_hunk_to_right(right_lines: list[str], change: Change) -> list[str]:
    """Copy the left hunk into the right document. Equal hunks are unchanged."""
    lines = list(right_lines)
    start = max(change.right_start - 1, 0)
    if change.kind == "added":
        del lines[start : start + len(change.right)]
    elif change.kind == "removed":
        lines[start:start] = list(change.left)
    elif change.kind == "changed":
        lines[start : start + len(change.right)] = list(change.left)
    return lines

"""Text compare engine.

Aligns normalised lines, keeps originals for display, and marks exact
character differences on changed lines. No UI imports.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Sequence

from compare_tool.core.models import Change, InlineSpan, LinePair
from compare_tool.core.rules import Rules


class TextEngine:
    def compare(
        self,
        left: Sequence[str],
        right: Sequence[str],
        rules: Rules | None = None,
    ) -> list[Change]:
        rules = rules or Rules()
        left_lines = list(left)
        right_lines = list(right)
        left_norm = [rules.normalize(line) for line in left_lines]
        right_norm = [rules.normalize(line) for line in right_lines]

        matcher = SequenceMatcher(a=left_norm, b=right_norm, autojunk=False)
        changes: list[Change] = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            left_block = left_lines[i1:i2]
            right_block = right_lines[j1:j2]
            if tag == "equal":
                kind = "equal"
                pairs: list[LinePair] = []
            elif tag == "insert":
                kind = "added"
                pairs = []
            elif tag == "delete":
                kind = "removed"
                pairs = []
            else:
                kind = "changed"
                pairs = _pair_changed_lines(left_block, right_block)

            changes.append(
                Change(
                    kind=kind,
                    left=left_block,
                    right=right_block,
                    left_start=i1 + 1,
                    right_start=j1 + 1,
                    pairs=pairs,
                )
            )
        return changes


def difference_count(changes: Sequence[Change]) -> int:
    """Count hunks that are not equal."""
    return sum(1 for change in changes if change.kind != "equal")


def _pair_changed_lines(left: list[str], right: list[str]) -> list[LinePair]:
    pairs: list[LinePair] = []
    limit = max(len(left), len(right))
    for index in range(limit):
        left_line = left[index] if index < len(left) else ""
        right_line = right[index] if index < len(right) else ""
        left_spans, right_spans = char_diff_spans(left_line, right_line)
        pairs.append(
            LinePair(
                left=left_line,
                right=right_line,
                left_spans=left_spans,
                right_spans=right_spans,
            )
        )
    return pairs


def char_diff_spans(left: str, right: str) -> tuple[list[InlineSpan], list[InlineSpan]]:
    """Return character ranges that differ between two lines."""
    matcher = SequenceMatcher(a=left, b=right, autojunk=False)
    left_spans: list[InlineSpan] = []
    right_spans: list[InlineSpan] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if i1 != i2:
            left_spans.append(InlineSpan(i1, i2))
        if j1 != j2:
            right_spans.append(InlineSpan(j1, j2))
    return left_spans, right_spans

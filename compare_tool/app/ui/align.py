"""Turn engine Change hunks into side-by-side display rows. No Qt imports."""

from __future__ import annotations

from dataclasses import dataclass

from compare_tool.core.models import Change


@dataclass
class DiffRow:
    left_no: int | None
    right_no: int | None
    left_text: str
    right_text: str
    kind: str  # equal, added, removed, changed

    @property
    def marker(self) -> str:
        return {"equal": " ", "added": "+", "removed": "-", "changed": "~"}[self.kind]

    @property
    def is_difference(self) -> bool:
        return self.kind != "equal"


def rows_from_changes(changes: list[Change]) -> list[DiffRow]:
    rows: list[DiffRow] = []
    for change in changes:
        if change.kind == "equal":
            for offset, (left, right) in enumerate(zip(change.left, change.right)):
                rows.append(
                    DiffRow(
                        left_no=change.left_start + offset,
                        right_no=change.right_start + offset,
                        left_text=left,
                        right_text=right,
                        kind="equal",
                    )
                )
        elif change.kind == "added":
            for offset, right in enumerate(change.right):
                rows.append(
                    DiffRow(
                        left_no=None,
                        right_no=change.right_start + offset,
                        left_text="",
                        right_text=right,
                        kind="added",
                    )
                )
        elif change.kind == "removed":
            for offset, left in enumerate(change.left):
                rows.append(
                    DiffRow(
                        left_no=change.left_start + offset,
                        right_no=None,
                        left_text=left,
                        right_text="",
                        kind="removed",
                    )
                )
        else:
            for offset, pair in enumerate(change.pairs):
                left_no = (
                    change.left_start + offset if offset < len(change.left) else None
                )
                right_no = (
                    change.right_start + offset if offset < len(change.right) else None
                )
                if left_no is None:
                    kind = "added"
                elif right_no is None:
                    kind = "removed"
                else:
                    kind = "changed"
                rows.append(
                    DiffRow(
                        left_no=left_no,
                        right_no=right_no,
                        left_text=pair.left,
                        right_text=pair.right,
                        kind=kind,
                    )
                )
    return rows


def difference_row_indexes(rows: list[DiffRow]) -> list[int]:
    """First row of each difference block, for Prev / Next."""
    indexes: list[int] = []
    previous_diff = False
    for index, row in enumerate(rows):
        if row.is_difference and not previous_diff:
            indexes.append(index)
        previous_diff = row.is_difference
    return indexes

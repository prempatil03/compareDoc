"""Phase 3 tests for side-by-side row alignment."""

from compare_tool.app.ui.align import difference_row_indexes, rows_from_changes
from compare_tool.core.rules import Rules
from compare_tool.engines.text import TextEngine


def test_rows_mark_changed_and_equal_lines():
    changes = TextEngine().compare(
        ["Hello", "old", "same"],
        ["Hello", "new", "same"],
        Rules(),
    )
    rows = rows_from_changes(changes)
    assert rows[0].kind == "equal"
    assert rows[1].kind == "changed"
    assert rows[1].marker == "~"
    assert rows[1].left_text == "old"
    assert rows[1].right_text == "new"
    assert difference_row_indexes(rows) == [1]


def test_added_and_removed_rows_have_markers():
    added = rows_from_changes(TextEngine().compare(["a"], ["a", "b"], Rules()))
    removed = rows_from_changes(TextEngine().compare(["a", "b"], ["a"], Rules()))
    assert added[-1].kind == "added"
    assert added[-1].marker == "+"
    assert added[-1].left_no is None
    assert removed[-1].kind == "removed"
    assert removed[-1].marker == "-"
    assert removed[-1].right_no is None

"""Phase 1 tests for the text engine and local reader."""

from __future__ import annotations

from pathlib import Path

import pytest

from compare_tool.core.models import Source
from compare_tool.core.rules import Rules
from compare_tool.engines.text import TextEngine, char_diff_spans, difference_count
from compare_tool.sources.local import ReadError, load_text

FIXTURES = Path(__file__).parent / "fixtures" / "text"


def _compare_files(left_name: str, right_name: str):
    left = load_text(Source(kind="file", path=str(FIXTURES / left_name)))
    right = load_text(Source(kind="file", path=str(FIXTURES / right_name)))
    return left, right, TextEngine().compare(left.lines, right.lines, Rules())


def test_sample_files_show_changed_lines():
    _left, _right, changes = _compare_files("left_sample.txt", "right_sample.txt")
    kinds = [change.kind for change in changes]
    assert "changed" in kinds
    assert difference_count(changes) == 2
    changed = [change for change in changes if change.kind == "changed"]
    assert changed[0].left == ["This is the left file."]
    assert changed[0].right == ["This is the right file."]
    assert changed[0].pairs[0].left_spans
    assert changed[0].pairs[0].right_spans


def test_identical_files_have_no_differences():
    _left, _right, changes = _compare_files("left_sample.txt", "left_sample.txt")
    assert difference_count(changes) == 0
    assert all(change.kind == "equal" for change in changes)


def test_empty_files_match():
    _left, _right, changes = _compare_files("empty.txt", "empty.txt")
    assert difference_count(changes) == 0
    assert changes == []


def test_empty_vs_text_is_added():
    _left, _right, changes = _compare_files("empty.txt", "left_sample.txt")
    assert len(changes) == 1
    assert changes[0].kind == "added"
    assert changes[0].left == []
    assert changes[0].right[0] == "Hello world"


def test_crlf_and_lf_same_text_are_equal(tmp_path: Path):
    lf_path = tmp_path / "lf.txt"
    lf_path.write_text("line one\nline two\nline three\n", encoding="utf-8", newline="\n")
    crlf = load_text(Source(kind="file", path=str(FIXTURES / "crlf_sample.txt")))
    lf = load_text(Source(kind="file", path=str(lf_path)))
    changes = TextEngine().compare(crlf.lines, lf.lines, Rules())
    assert difference_count(changes) == 0
    assert crlf.newline == "\r\n"
    assert lf.newline == "\n"


def test_unicode_file_reads_and_matches():
    doc = load_text(Source(kind="file", path=str(FIXTURES / "unicode_sample.txt")))
    assert doc.encoding.startswith("utf-8")
    assert "日本語テスト" in doc.lines
    assert "🙂" in "".join(doc.lines)
    changes = TextEngine().compare(doc.lines, doc.lines, Rules())
    assert difference_count(changes) == 0


def test_paste_buffer_compare():
    left = load_text(Source(kind="text_buffer", text="alpha\nbeta\n"))
    right = load_text(Source(kind="text_buffer", text="alpha\ngamma\n"))
    changes = TextEngine().compare(left.lines, right.lines, Rules())
    assert difference_count(changes) == 1
    assert any(change.kind == "changed" for change in changes)


def test_char_diff_marks_only_changed_part():
    left_spans, right_spans = char_diff_spans("Value: old", "Value: new")
    assert left_spans[0].start == 7
    assert right_spans[0].start == 7


def test_binary_file_is_rejected():
    with pytest.raises(ReadError, match="Binary file"):
        load_text(Source(kind="file", path=str(FIXTURES / "binary_sample.bin")))


def test_missing_file_is_an_error():
    with pytest.raises(ReadError, match="Path not found"):
        load_text(Source(kind="file", path=str(FIXTURES / "does-not-exist.txt")))


def test_folder_path_is_an_error():
    with pytest.raises(ReadError, match="folder"):
        load_text(Source(kind="file", path=str(FIXTURES)))

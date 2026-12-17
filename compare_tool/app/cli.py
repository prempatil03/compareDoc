"""Command-line entry for text compare.

Phase 1: compare two files and/or pasted text. Folder compare comes in Phase 2.
"""

from __future__ import annotations

import argparse
import sys

from compare_tool.core.models import Change, Source
from compare_tool.core.rules import Rules
from compare_tool.engines.text import TextEngine, difference_count
from compare_tool.sources.local import ReadError, TextDocument, load_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="compare_tool",
        description="Compare two text files or pasted text. Read-only.",
    )
    parser.add_argument("left", nargs="?", help="Left file path")
    parser.add_argument("right", nargs="?", help="Right file path")
    parser.add_argument("--left-text", dest="left_text", help="Left pasted/typed text")
    parser.add_argument("--right-text", dest="right_text", help="Right pasted/typed text")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        left_source = _source_from_args(args.left, args.left_text, "left")
        right_source = _source_from_args(args.right, args.right_text, "right")
        left_doc = load_text(left_source)
        right_doc = load_text(right_source)
    except ReadError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    changes = TextEngine().compare(left_doc.lines, right_doc.lines, Rules())
    _print_report(left_doc, right_doc, changes)
    return 0 if difference_count(changes) == 0 else 1


def _source_from_args(path: str | None, text: str | None, side: str) -> Source:
    if text is not None and path:
        raise ReadError(f"Use either a {side} path or --{side}-text, not both.")
    if text is not None:
        return Source(kind="text_buffer", text=text, label=f"{side} paste")
    if path:
        return Source(kind="file", path=path, label=path)
    raise ReadError(f"Missing {side} input. Give a file path or --{side}-text.")


def _print_report(
    left_doc: TextDocument,
    right_doc: TextDocument,
    changes: list[Change],
) -> None:
    left_name = left_doc.path or left_doc.source.label or "left"
    right_name = right_doc.path or right_doc.source.label or "right"
    print(f"left:  {left_name}  ({left_doc.encoding})")
    print(f"right: {right_name}  ({right_doc.encoding})")
    print(f"differences: {difference_count(changes)}")

    for change in changes:
        if change.kind == "equal":
            continue
        print(f"@@ {change.kind}  left:{change.left_start}  right:{change.right_start}")
        if change.kind == "changed":
            for pair in change.pairs:
                _print_changed_pair(pair.left, pair.right, pair.left_spans, pair.right_spans)
        else:
            for line in change.left:
                print(f"- {line}")
            for line in change.right:
                print(f"+ {line}")


def _print_changed_pair(left: str, right: str, left_spans, right_spans) -> None:
    print(f"~ L {left}")
    print(f"    {_span_marker(left, left_spans)}")
    print(f"~ R {right}")
    print(f"    {_span_marker(right, right_spans)}")


def _span_marker(line: str, spans) -> str:
    """Caret line aligned under the text after the '~ L ' / '~ R ' prefix."""
    marks = [" "] * max(len(line), 1)
    for span in spans:
        for index in range(span.start, min(span.end, len(marks))):
            marks[index] = "^"
    return "".join(marks).rstrip()


if __name__ == "__main__":
    raise SystemExit(main())

"""Command-line entry for text and folder compare.

Text: files and/or pasted text. Folder: two directory paths.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from compare_tool.core.models import Change, FolderEntry, Source
from compare_tool.core.rules import Rules
from compare_tool.engines.folder import FolderEngine
from compare_tool.engines.folder import difference_count as folder_difference_count
from compare_tool.engines.text import TextEngine, difference_count
from compare_tool.sources.local import (
    JobCancelled,
    JobControl,
    ReadError,
    TextDocument,
    load_text,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="compare_tool",
        description="Compare two text files, pasted text, or two folders. Read-only.",
    )
    parser.add_argument("left", nargs="?", help="Left file or folder path")
    parser.add_argument("right", nargs="?", help="Right file or folder path")
    parser.add_argument("--left-text", dest="left_text", help="Left pasted/typed text")
    parser.add_argument("--right-text", dest="right_text", help="Right pasted/typed text")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Folder compare: trust size and modified time when both match",
    )
    parser.add_argument(
        "--differences",
        action="store_true",
        help="Folder compare: hide paths that are the same",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if _is_folder_compare(args):
            return _run_folder(args)
        return _run_text(args)
    except JobCancelled as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ReadError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _is_folder_compare(args: argparse.Namespace) -> bool:
    if args.left_text is not None or args.right_text is not None:
        return False
    if not args.left or not args.right:
        return False
    left = Path(args.left)
    right = Path(args.right)
    return left.is_dir() and right.is_dir()


def _run_text(args: argparse.Namespace) -> int:
    left_source = _source_from_args(args.left, args.left_text, "left")
    right_source = _source_from_args(args.right, args.right_text, "right")
    left_doc = load_text(left_source)
    right_doc = load_text(right_source)
    changes = TextEngine().compare(left_doc.lines, right_doc.lines, Rules())
    _print_text_report(left_doc, right_doc, changes)
    return 0 if difference_count(changes) == 0 else 1


def _run_folder(args: argparse.Namespace) -> int:
    left = Path(args.left)
    right = Path(args.right)
    if left.is_dir() != right.is_dir():
        raise ReadError("Folder compare needs two folders.")

    def progress(current: int, total: int, label: str) -> None:
        print(f"progress: {current}/{total} {label}", file=sys.stderr)

    control = JobControl(progress=progress)
    try:
        entries = FolderEngine().compare(
            left,
            right,
            Rules(),
            quick=args.quick,
            control=control,
        )
    except KeyboardInterrupt:
        control.cancel()
        raise JobCancelled("Compare cancelled.") from None

    _print_folder_report(left, right, entries, differences_only=args.differences)
    if any(entry.status == "error" for entry in entries):
        return 2
    return 0 if folder_difference_count(entries) == 0 else 1


def _source_from_args(path: str | None, text: str | None, side: str) -> Source:
    if text is not None and path:
        raise ReadError(f"Use either a {side} path or --{side}-text, not both.")
    if text is not None:
        return Source(kind="text_buffer", text=text, label=f"{side} paste")
    if path:
        source_path = Path(path)
        if source_path.is_dir():
            raise ReadError(f"Path is a folder, not a file: {source_path}")
        return Source(kind="file", path=path, label=path)
    raise ReadError(f"Missing {side} input. Give a file path or --{side}-text.")


def _print_text_report(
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


def _print_folder_report(
    left: Path,
    right: Path,
    entries: list[FolderEntry],
    *,
    differences_only: bool,
) -> None:
    print(f"left:  {left}")
    print(f"right: {right}")
    print(f"differences: {folder_difference_count(entries)}")
    print(f"{'Name':<28} {'Status':<12} {'Left size':<10} {'Right size'}")
    for entry in entries:
        if differences_only and entry.status == "same":
            continue
        left_size = "" if entry.left_size is None else str(entry.left_size)
        right_size = "" if entry.right_size is None else str(entry.right_size)
        status = entry.status.replace("_", " ")
        print(f"{entry.relative_path:<28} {status:<12} {left_size:<10} {right_size}")
        if entry.message:
            print(f"  {entry.message}")


if __name__ == "__main__":
    raise SystemExit(main())

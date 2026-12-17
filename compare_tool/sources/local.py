"""Local filesystem and pasted-text readers.

Compare stays read-only. Binary files are detected and not decoded as text.
Folder listing and chunked hashing support folder compare.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

from compare_tool.core.models import Source

CHUNK_SIZE = 1024 * 1024
BINARY_PROBE = 8192


class ReadError(Exception):
    """Raised when a source cannot be read for text compare."""


@dataclass
class TextDocument:
    """Decoded text ready for the text engine."""

    source: Source
    encoding: str
    lines: list[str]
    newline: str
    path: str | None = None


def load_text(source: Source) -> TextDocument:
    """Read a file or text buffer and split it into original lines."""
    if source.kind == "text_buffer":
        text = source.text if source.text is not None else ""
        lines, newline = split_lines(text)
        return TextDocument(
            source=source,
            encoding="utf-8",
            lines=lines,
            newline=newline,
            path=None,
        )

    if source.kind != "file":
        raise ReadError(f"Text compare cannot read source kind: {source.kind}")

    if not source.path:
        raise ReadError("File source needs a path.")

    path = Path(source.path)
    if not path.exists():
        raise ReadError(f"Path not found: {path}")
    if path.is_dir():
        raise ReadError(f"Path is a folder, not a file: {path}")

    try:
        data = read_bytes(path)
    except PermissionError as exc:
        raise ReadError(f"Permission denied: {path}") from exc
    except OSError as exc:
        raise ReadError(f"Cannot read file: {path} ({exc})") from exc

    if is_binary(data):
        raise ReadError(f"Binary file, text compare skipped: {path}")

    encoding, text = decode_bytes(data)
    lines, newline = split_lines(text)
    return TextDocument(
        source=source,
        encoding=encoding,
        lines=lines,
        newline=newline,
        path=str(path),
    )


def read_bytes(path: Path, chunk_size: int = CHUNK_SIZE) -> bytes:
    """Read a file in chunks so large files do not rely on one huge read call."""
    parts: list[bytes] = []
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            parts.append(chunk)
    return b"".join(parts)


def is_binary(data: bytes) -> bool:
    """Treat NUL bytes in the first probe as binary."""
    probe = data[:BINARY_PROBE]
    return b"\x00" in probe


def decode_bytes(data: bytes) -> tuple[str, str]:
    """Detect encoding from BOM or UTF-8, then fall back to Windows-1252 / Latin-1."""
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return "utf-16", data.decode("utf-16")
    if data.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig", data.decode("utf-8-sig")

    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return encoding, data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return "latin-1", data.decode("latin-1", errors="replace")


def split_lines(text: str) -> tuple[list[str], str]:
    """Split lines and remember the dominant newline style. Strip endings for compare."""
    if "\r\n" in text:
        newline = "\r\n"
    elif "\r" in text:
        newline = "\r"
    else:
        newline = "\n"
    return text.splitlines(), newline


@dataclass
class PathInfo:
    """One file or folder found under a compare root."""

    relative_path: str
    abs_path: Path
    is_dir: bool
    size: int | None = None
    mtime: float | None = None
    error: str | None = None


class JobCancelled(Exception):
    """Raised when the user cancels a running compare."""


class JobControl:
    """Progress and cancel hooks shared by long compares."""

    def __init__(self, progress=None) -> None:
        self._cancelled = False
        self.progress = progress

    def cancel(self) -> None:
        self._cancelled = True

    def is_cancelled(self) -> bool:
        return self._cancelled

    def check(self) -> None:
        if self._cancelled:
            raise JobCancelled("Compare cancelled.")

    def report(self, current: int, total: int, label: str) -> None:
        if self.progress is not None:
            self.progress(current, total, label)


def list_tree(root: Path, control: JobControl | None = None) -> dict[str, PathInfo]:
    """List files and folders under root, keyed by relative POSIX path."""
    control = control or JobControl()
    root = root.resolve()
    if not root.exists():
        raise ReadError(f"Path not found: {root}")
    if not root.is_dir():
        raise ReadError(f"Path is not a folder: {root}")

    items: dict[str, PathInfo] = {}

    def onerror(exc: OSError) -> None:
        failed = Path(getattr(exc, "filename", root))
        try:
            relative = failed.resolve().relative_to(root).as_posix()
        except ValueError:
            relative = failed.name or str(failed)
        items[relative] = PathInfo(
            relative_path=relative,
            abs_path=failed,
            is_dir=failed.is_dir() if failed.exists() else True,
            error=f"Cannot read: {exc}",
        )

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=onerror):
        control.check()
        dirnames.sort()
        filenames.sort()
        current = Path(dirpath)
        relative_dir = current.relative_to(root).as_posix()
        if relative_dir != ".":
            items[relative_dir] = PathInfo(
                relative_path=relative_dir,
                abs_path=current,
                is_dir=True,
            )
        for name in filenames:
            control.check()
            path = current / name
            relative = path.relative_to(root).as_posix()
            try:
                stat = path.stat()
                items[relative] = PathInfo(
                    relative_path=relative,
                    abs_path=path,
                    is_dir=False,
                    size=stat.st_size,
                    mtime=stat.st_mtime,
                )
            except OSError as exc:
                items[relative] = PathInfo(
                    relative_path=relative,
                    abs_path=path,
                    is_dir=False,
                    error=f"Cannot read: {exc}",
                )
    return items


def file_sha256(
    path: Path,
    chunk_size: int = CHUNK_SIZE,
    control: JobControl | None = None,
) -> str:
    """Hash a file in chunks so large files stay manageable."""
    control = control or JobControl()
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            control.check()
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()

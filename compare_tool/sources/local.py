"""Local filesystem and pasted-text readers.

Compare stays read-only. Binary files are detected and not decoded as text.
"""

from __future__ import annotations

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

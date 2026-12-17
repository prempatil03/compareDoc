"""HTML report export (escape content so it cannot run as script)."""

from __future__ import annotations

from html import escape
from pathlib import Path

from compare_tool.core.models import FolderEntry


def write_text_report(
    path: str | Path,
    left_label: str,
    right_label: str,
    rows: list,
) -> None:
    body_rows = []
    for row in rows:
        body_rows.append(
            "<tr class='{kind}'>"
            "<td>{mark}</td><td>{ln}</td><td><pre>{left}</pre></td>"
            "<td>{rn}</td><td><pre>{right}</pre></td>"
            "</tr>".format(
                kind=escape(row.kind),
                mark=escape(row.marker),
                ln="" if row.left_no is None else row.left_no,
                rn="" if row.right_no is None else row.right_no,
                left=escape(row.left_text),
                right=escape(row.right_text),
            )
        )
    html = _page(
        "Text compare report",
        f"<p>Left: {escape(left_label)}<br>Right: {escape(right_label)}</p>"
        "<table><thead><tr><th></th><th>Left</th><th>Text</th>"
        "<th>Right</th><th>Text</th></tr></thead><tbody>"
        + "".join(body_rows)
        + "</tbody></table>",
    )
    Path(path).write_text(html, encoding="utf-8")


def write_folder_report(
    path: str | Path,
    left_label: str,
    right_label: str,
    entries: list[FolderEntry],
) -> None:
    body_rows = []
    for entry in entries:
        body_rows.append(
            "<tr class='{status}'><td>{name}</td><td>{status}</td>"
            "<td>{left}</td><td>{right}</td></tr>".format(
                status=escape(entry.status),
                name=escape(entry.relative_path),
                left="" if entry.left_size is None else entry.left_size,
                right="" if entry.right_size is None else entry.right_size,
            )
        )
    html = _page(
        "Folder compare report",
        f"<p>Left: {escape(left_label)}<br>Right: {escape(right_label)}</p>"
        "<table><thead><tr><th>Name</th><th>Status</th>"
        "<th>Left size</th><th>Right size</th></tr></thead><tbody>"
        + "".join(body_rows)
        + "</tbody></table>",
    )
    Path(path).write_text(html, encoding="utf-8")


def _page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{escape(title)}</title>
  <style>
    body {{ font-family: Segoe UI, sans-serif; margin: 24px; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #d5dde8; padding: 6px; vertical-align: top; }}
    pre {{ margin: 0; font-family: Consolas, monospace; white-space: pre-wrap; }}
    .added, .right_only {{ background: #d9f5df; }}
    .removed, .left_only {{ background: #fde2e1; }}
    .changed, .different {{ background: #fff1c9; }}
  </style>
</head>
<body>
  <h1>{escape(title)}</h1>
  {body}
</body>
</html>
"""

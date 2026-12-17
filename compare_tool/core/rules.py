"""Ignore rules.

V1 stub keeps original lines. V2 will honour ignore_whitespace and ignore_case.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Rules:
    ignore_whitespace: bool = False
    ignore_case: bool = False

    def normalize(self, line: str) -> str:
        """Return the copy used for alignment. Original text stays for display."""
        return line

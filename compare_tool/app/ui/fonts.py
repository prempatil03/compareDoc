"""Pick readable UI and code fonts available on this computer."""

from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase

UI_CANDIDATES = (
    "Segoe UI Variable",
    "Segoe UI",
    "Calibri",
    "Candara",
    "Noto Sans",
    "Arial",
)
MONO_CANDIDATES = (
    "Cascadia Mono",
    "Cascadia Code",
    "Consolas",
    "Lucida Console",
    "Courier New",
)


def _first_available(names: tuple[str, ...], fallback: str) -> str:
    installed = set(QFontDatabase.families())
    for name in names:
        if name in installed:
            return name
    return fallback


def ui_family() -> str:
    return _first_available(UI_CANDIDATES, "Segoe UI")


def mono_family() -> str:
    return _first_available(MONO_CANDIDATES, "Consolas")


def ui_font(size: int = 11, bold: bool = False) -> QFont:
    font = QFont(ui_family(), size)
    font.setBold(bold)
    font.setStyleHint(QFont.SansSerif)
    return font


def mono_font(size: int = 12) -> QFont:
    font = QFont(mono_family(), size)
    font.setStyleHint(QFont.Monospace)
    font.setFixedPitch(True)
    return font

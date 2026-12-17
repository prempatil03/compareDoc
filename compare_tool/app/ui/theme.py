"""Light and dark colours for the desktop UI."""

from __future__ import annotations

from compare_tool.app.ui.fonts import mono_family, ui_family

LIGHT = {
    "window": "#f4efe4",
    "window_deep": "#e7dcc8",
    "text": "#14203a",
    "base": "#fffaf2",
    "alt": "#f3ead8",
    "border": "#d4c4a4",
    "button": "#fffaf2",
    "primary": "#1f4fd6",
    "primary_text": "#fffaf2",
    "added": "#d7f0dc",
    "removed": "#f8d9d4",
    "changed": "#f8e7b8",
    "muted": "#5b6478",
    "card": "#fffaf2",
    "accent": "#b8860b",
    "rail": "#16306e",
    "rail_deep": "#0d1d45",
    "rail_text": "#f7f1e3",
    "rail_muted": "#d5def0",
    "files": "#2458e6",
    "files_deep": "#1739a8",
    "folders": "#d4a017",
    "folders_deep": "#a67c0c",
    "files_text": "#fffaf2",
    "folders_text": "#1a1408",
    "recent": "#ffffff",
    "recent_text": "#10203a",
    "recent_border": "#1f4fd6",
    "recent_item": "#eef3ff",
    "recent_hover": "#d9e4ff",
}

DARK = {
    "window": "#0c1b3d",
    "window_deep": "#071228",
    "text": "#f7f1e3",
    "base": "#132750",
    "alt": "#1a3160",
    "border": "#3d5a8f",
    "button": "#17305c",
    "primary": "#e0b84a",
    "primary_text": "#14203a",
    "added": "#1b3d2a",
    "removed": "#4a2424",
    "changed": "#4a3d18",
    "muted": "#c5d0e8",
    "card": "#132750",
    "accent": "#e6c35c",
    "rail": "#102656",
    "rail_deep": "#081433",
    "rail_text": "#f7f1e3",
    "rail_muted": "#c9d4ea",
    "files": "#3d6dff",
    "files_deep": "#2146c7",
    "folders": "#e0b84a",
    "folders_deep": "#b8902a",
    "files_text": "#f7f1e3",
    "folders_text": "#1a1408",
    "recent": "#173462",
    "recent_text": "#f7f1e3",
    "recent_border": "#e0b84a",
    "recent_item": "#1d3d73",
    "recent_hover": "#27508f",
}


def palette_for(theme: str) -> dict[str, str]:
    return DARK if theme == "dark" else LIGHT


def stylesheet(theme: str) -> str:
    c = palette_for(theme)
    ui = ui_family()
    mono = mono_family()
    return f"""
    QMainWindow, QWidget {{
        background: {c["window"]};
        color: {c["text"]};
        font-family: "{ui}";
        font-size: 14px;
    }}
    QLabel#Title {{
        font-size: 32px;
        font-weight: 700;
        color: {c["text"]};
        background: transparent;
    }}
    QLabel#HomeKicker {{
        color: {c["accent"]};
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.4px;
        background: transparent;
    }}
    QLabel#Subtitle, QLabel#Hint {{
        color: {c["muted"]};
        font-size: 14px;
        background: transparent;
    }}
    QLabel#Section {{
        font-size: 16px;
        font-weight: 600;
        background: transparent;
    }}
    QLabel#RecentTitle {{
        font-size: 17px;
        font-weight: 700;
        color: {c["text"]};
        background: transparent;
    }}
    QFrame#Card {{
        background: {c["card"]};
        border: 1px solid {c["border"]};
        border-radius: 12px;
    }}
    QWidget#HomeRail, QWidget#HomeBoard, QWidget#HomeFiles, QWidget#HomeFolders {{
        background: transparent;
        border: none;
    }}
    QWidget#HomeRail QLabel {{
        background: transparent;
        color: {c["rail_text"]};
    }}
    QLabel#HomeBrand {{
        font-size: 28px;
        font-weight: 700;
        color: {c["rail_text"]};
    }}
    QLabel#HomeTag, QLabel#HomeKeys {{
        color: {c["rail_muted"]};
        font-size: 13px;
    }}
    QLabel#HomeHow {{
        font-size: 12px;
        font-weight: 700;
        color: {c["accent"]};
        letter-spacing: 1.2px;
    }}
    QLabel#HomeSteps {{
        color: {c["rail_text"]};
        font-size: 14px;
        line-height: 1.4;
    }}
    QLabel#EmptyRecent {{
        color: {c["recent_text"]};
        background: {c["recent"]};
        border: 2px solid {c["recent_border"]};
        border-radius: 12px;
        padding: 16px;
    }}
    QLineEdit, QPlainTextEdit, QTableView, QTableWidget, QListWidget, QComboBox {{
        background: {c["base"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 6px;
        padding: 6px;
        selection-background-color: {c["primary"]};
        selection-color: {c["primary_text"]};
    }}
    QListWidget#RecentList {{
        padding: 8px;
        border-radius: 14px;
        background: {c["recent"]};
        color: {c["recent_text"]};
        border: 2px solid {c["recent_border"]};
        outline: none;
    }}
    QListWidget#RecentList::item {{
        padding: 12px 14px;
        border-radius: 8px;
        margin: 3px 0;
        color: {c["recent_text"]};
        background: {c["recent_item"]};
        font-weight: 600;
    }}
    QListWidget#RecentList::item:hover {{
        background: {c["recent_hover"]};
        color: {c["recent_text"]};
    }}
    QListWidget#RecentList::item:selected {{
        background: {c["primary"]};
        color: {c["primary_text"]};
    }}
    QPlainTextEdit, QTableWidget {{
        font-family: "{mono}";
        font-size: 13px;
    }}
    QPushButton {{
        background: {c["button"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        border-radius: 8px;
        padding: 8px 14px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        border-color: {c["primary"]};
    }}
    QPushButton:disabled {{
        color: {c["muted"]};
    }}
    QPushButton#Primary {{
        background: {c["primary"]};
        color: {c["primary_text"]};
        border: 1px solid {c["primary"]};
    }}
    QPushButton#CardButton {{
        text-align: left;
        padding: 18px 20px;
        font-size: 16px;
        min-height: 72px;
    }}
    QHeaderView::section {{
        background: {c["alt"]};
        color: {c["text"]};
        border: 1px solid {c["border"]};
        padding: 6px;
        font-weight: 600;
    }}
    QStatusBar, QMenuBar, QMenu {{
        background: {c["window"]};
        color: {c["text"]};
        font-family: "{ui}";
    }}
    QProgressBar {{
        border: 1px solid {c["border"]};
        background: {c["base"]};
        border-radius: 6px;
        text-align: center;
    }}
    QProgressBar::chunk {{
        background: {c["primary"]};
        border-radius: 6px;
    }}
    """


def row_background(theme: str, kind: str) -> str | None:
    if kind == "equal":
        return None
    return palette_for(theme).get(kind)

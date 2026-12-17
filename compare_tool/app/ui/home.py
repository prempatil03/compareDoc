"""Home screen: choose text compare or folder compare."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from compare_tool.app.ui.fonts import ui_font
from compare_tool.app.ui.theme import palette_for


def _short_name(value: str) -> str:
    if not value or value == "paste":
        return "pasted text"
    name = Path(value).name
    return name or value


def _skew_path(rect: QRectF, skew: float) -> QPainterPath:
    path = QPainterPath()
    path.moveTo(rect.left() + skew, rect.top())
    path.lineTo(rect.right(), rect.top())
    path.lineTo(rect.right() - skew, rect.bottom())
    path.lineTo(rect.left(), rect.bottom())
    path.closeSubpath()
    return path


class HomeRail(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("HomeRail")
        self.setFixedWidth(308)
        self.theme = "dark"
        self._shift = 0.0

        brand = QLabel("compareDoc")
        brand.setObjectName("HomeBrand")
        tag = QLabel("Offline compare and merge")
        tag.setObjectName("HomeTag")
        tag.setWordWrap(True)

        how = QLabel("HOW IT WORKS")
        how.setObjectName("HomeHow")
        steps = QLabel(
            "1. Choose two files, two folders, or paste text.\n"
            "2. Compare and review each marked difference.\n"
            "3. Take only the left pieces you want.\n"
            "4. Undo one step at a time, then Save."
        )
        steps.setObjectName("HomeSteps")
        steps.setWordWrap(True)

        keys = QLabel("F5 compare    F7 / F8 differences\nCtrl+Z undo    Ctrl+O open")
        keys.setObjectName("HomeKeys")
        keys.setWordWrap(True)

        inner = QVBoxLayout(self)
        inner.setContentsMargins(28, 34, 42, 28)
        inner.setSpacing(10)
        inner.addWidget(brand)
        inner.addWidget(tag)
        inner.addSpacing(22)
        inner.addWidget(how)
        inner.addWidget(steps)
        inner.addStretch(1)
        inner.addWidget(keys)

        self._anim = QPropertyAnimation(self, b"shift", self)
        self._anim.setDuration(520)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        self.update()

    def play_intro(self) -> None:
        self._anim.stop()
        self._anim.setStartValue(18.0)
        self._anim.setEndValue(0.0)
        self._anim.start()

    def get_shift(self) -> float:
        return self._shift

    def set_shift(self, value: float) -> None:
        self._shift = float(value)
        self.update()

    shift = Property(float, get_shift, set_shift)

    def paintEvent(self, event) -> None:
        colours = palette_for(self.theme)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(-self._shift, 0)

        rect = QRectF(self.rect()).adjusted(0, 0, 28, 0)
        path = QPainterPath()
        path.moveTo(rect.left(), rect.top())
        path.lineTo(rect.right() - 34, rect.top())
        path.lineTo(rect.right(), rect.bottom())
        path.lineTo(rect.left(), rect.bottom())
        path.closeSubpath()

        fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
        fill.setColorAt(0.0, QColor(colours["rail"]))
        fill.setColorAt(1.0, QColor(colours["rail_deep"]))
        painter.fillPath(path, fill)

        slash = QPolygonF(
            [
                QPointF(rect.right() - 58, rect.top()),
                QPointF(rect.right() - 34, rect.top()),
                QPointF(rect.right(), rect.bottom()),
                QPointF(rect.right() - 24, rect.bottom()),
            ]
        )
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(colours["files"]))
        painter.drawPolygon(slash)

        accent = QPolygonF(
            [
                QPointF(rect.right() - 78, rect.top()),
                QPointF(rect.right() - 66, rect.top()),
                QPointF(rect.right() - 32, rect.bottom()),
                QPointF(rect.right() - 44, rect.bottom()),
            ]
        )
        painter.setBrush(QColor(colours["folders"]))
        painter.drawPolygon(accent)


class HomeBoard(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("HomeBoard")
        self.theme = "dark"

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        self.update()

    def paintEvent(self, event) -> None:
        colours = palette_for(self.theme)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())

        wash = QLinearGradient(rect.topLeft(), rect.bottomRight())
        wash.setColorAt(0.0, QColor(colours["window"]))
        wash.setColorAt(1.0, QColor(colours["window_deep"]))
        painter.fillRect(rect, wash)

        band = QPolygonF(
            [
                QPointF(rect.width() * 0.42, 0),
                QPointF(rect.width(), 0),
                QPointF(rect.width(), rect.height() * 0.28),
                QPointF(rect.width() * 0.58, rect.height() * 0.18),
            ]
        )
        glow = QColor(colours["files"])
        glow.setAlpha(52)
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawPolygon(band)

        slash = QPolygonF(
            [
                QPointF(rect.width() * 0.72, rect.height()),
                QPointF(rect.width(), rect.height() * 0.62),
                QPointF(rect.width(), rect.height()),
            ]
        )
        warm = QColor(colours["folders"])
        warm.setAlpha(48)
        painter.setBrush(warm)
        painter.drawPolygon(slash)


class HomeActionCard(QWidget):
    clicked = Signal()

    def __init__(self, title: str, subtitle: str, kind: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("HomeFiles" if kind == "files" else "HomeFolders")
        self.title = title
        self.subtitle = subtitle
        self.kind = kind
        self.theme = "dark"
        self._hover = 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumHeight(148)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAccessibleName(title)

        self._anim = QPropertyAnimation(self, b"hover", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        self.update()

    def get_hover(self) -> float:
        return self._hover

    def set_hover(self, value: float) -> None:
        self._hover = float(value)
        self.update()

    hover = Property(float, get_hover, set_hover)

    def enterEvent(self, event) -> None:
        self._animate_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._animate_hover(0.0)
        super().leaveEvent(event)

    def focusInEvent(self, event) -> None:
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event) -> None:
        self.update()
        super().focusOutEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
            return
        super().keyPressEvent(event)

    def _animate_hover(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(target)
        self._anim.start()

    def paintEvent(self, event) -> None:
        colours = palette_for(self.theme)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        lift = 12.0 * self._hover
        skew = 18.0 + (8.0 * self._hover)
        rect = QRectF(self.rect()).adjusted(10, 12 - lift, -10, -14 - lift)
        path = _skew_path(rect, skew)

        shadow = QColor(0, 0, 0, 70 + int(40 * self._hover))
        painter.setPen(Qt.NoPen)
        painter.setBrush(shadow)
        painter.drawPath(_skew_path(rect.translated(0, 8 + lift), skew))

        start = QColor(colours[self.kind])
        end = QColor(colours[f"{self.kind}_deep"])
        fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
        fill.setColorAt(0.0, start.lighter(108 + int(10 * self._hover)))
        fill.setColorAt(1.0, end)
        painter.setBrush(fill)
        painter.drawPath(path)

        if self._hover > 0.05 or self.hasFocus():
            glow = QColor(colours[self.kind])
            glow.setAlpha(int(160 * max(self._hover, 0.7 if self.hasFocus() else 0)))
            painter.setPen(QPen(glow, 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(path)

        text = QColor(colours[f"{self.kind}_text"])
        painter.setPen(text)
        painter.setFont(ui_font(18, bold=True))
        painter.drawText(
            QRectF(rect.left() + 28, rect.top() + 28, rect.width() - 52, 32),
            Qt.AlignLeft | Qt.AlignVCenter,
            self.title,
        )
        painter.setFont(ui_font(12))
        muted = QColor(text)
        muted.setAlpha(220)
        painter.setPen(muted)
        painter.drawText(
            QRectF(rect.left() + 28, rect.top() + 64, rect.width() - 56, 48),
            Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
            self.subtitle,
        )


class HomeView(QWidget):
    compare_files = Signal()
    compare_folders = Signal()
    open_recent = Signal(str, str, str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.theme = "dark"
        self.rail = HomeRail()
        self.board = self._build_board()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.rail)
        layout.addWidget(self.board, 1)

        self.files_card.clicked.connect(self.compare_files.emit)
        self.folders_card.clicked.connect(self.compare_folders.emit)

    def _build_board(self) -> HomeBoard:
        board = HomeBoard()
        kicker = QLabel("MAIN PAGE")
        kicker.setObjectName("HomeKicker")
        title = QLabel("Start a compare")
        title.setObjectName("Title")
        subtitle = QLabel(
            "Pick a job below. Comparison stays read-only until you take a merge piece."
        )
        subtitle.setObjectName("Subtitle")
        subtitle.setWordWrap(True)

        self.files_card = HomeActionCard(
            "Compare files",
            "Open two files, or paste text on either side.",
            "files",
        )
        self.folders_card = HomeActionCard(
            "Compare folders",
            "See what is the same, different, or only on one side.",
            "folders",
        )

        cards = QHBoxLayout()
        cards.setSpacing(18)
        cards.addWidget(self.files_card)
        cards.addWidget(self.folders_card)

        recent_label = QLabel("Recent comparisons")
        recent_label.setObjectName("RecentTitle")
        self.recent_hint = QLabel("Double-click a recent item to open it again.")
        self.recent_hint.setObjectName("Hint")
        self.empty_recent = QLabel("No recent compares yet. Start with Compare files or Compare folders.")
        self.empty_recent.setObjectName("EmptyRecent")
        self.empty_recent.setWordWrap(True)

        self.recent = QListWidget()
        self.recent.setObjectName("RecentList")
        self.recent.itemDoubleClicked.connect(self._open_item)

        inner = QVBoxLayout(board)
        inner.setContentsMargins(36, 28, 32, 28)
        inner.setSpacing(12)
        inner.addWidget(kicker)
        inner.addWidget(title)
        inner.addWidget(subtitle)
        inner.addSpacing(6)
        inner.addLayout(cards)
        inner.addSpacing(10)
        inner.addWidget(recent_label)
        inner.addWidget(self.recent_hint)
        inner.addWidget(self.empty_recent)
        inner.addWidget(self.recent, 1)

        self._intro_targets = [kicker, title, subtitle, self.files_card, self.folders_card]
        return board

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        self.rail.set_theme(theme)
        self.board.set_theme(theme)
        self.files_card.set_theme(theme)
        self.folders_card.set_theme(theme)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.play_intro()

    def play_intro(self) -> None:
        self.rail.play_intro()
        for index, widget in enumerate(self._intro_targets):
            effect = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(effect)
            anim = QPropertyAnimation(effect, b"opacity", widget)
            anim.setDuration(280)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.start()
            widget._intro_anim = anim
            widget._intro_effect = effect

    def set_recent(self, items: list[tuple[str, str, str]]) -> None:
        self.recent.clear()
        for kind, left, right in items:
            label = f"{kind}    {_short_name(left)}    ↔    {_short_name(right)}"
            item = QListWidgetItem(label)
            item.setData(256, (kind, left, right))
            item.setToolTip(f"{left}\n{right}")
            self.recent.addItem(item)
        has_items = bool(items)
        self.recent.setVisible(has_items)
        self.recent_hint.setVisible(has_items)
        self.empty_recent.setVisible(not has_items)

    def _open_item(self, item: QListWidgetItem) -> None:
        kind, left, right = item.data(256)
        self.open_recent.emit(kind, left, right)

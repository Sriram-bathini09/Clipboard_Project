from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)


def apply_elevation(widget, elevation, theme_manager=None):
    effect = widget.graphicsEffect()
    if not isinstance(effect, QGraphicsDropShadowEffect):
        effect = QGraphicsDropShadowEffect(widget)
        widget.setGraphicsEffect(effect)
    effect.setBlurRadius(elevation.blur)
    effect.setOffset(0, elevation.y)
    effect.setColor(parse_shadow_color(elevation.color))
    effect.setEnabled(True)
    return effect


def parse_shadow_color(value):
    value = value.strip()
    if len(value) == 9:
        rrggbb = value[1:7]
        alpha = int(value[7:9], 16)
        color = QColor(f"#{rrggbb}")
        color.setAlpha(alpha)
        return color
    color = QColor(value)
    if len(value) == 9:
        color.setAlpha(int(value[7:9], 16))
    return color


class ElevatedFrame(QFrame):
    def __init__(self, elevation_name="card", parent=None):
        super().__init__(parent)
        self.elevation_name = elevation_name
        self._elevation_effect = None

    def apply_theme(self, theme_manager):
        elevation = theme_manager.elevation(self.elevation_name)
        self._elevation_effect = apply_elevation(self, elevation, theme_manager)
        self.style().unpolish(self)
        self.style().polish(self)


class IconButton(QPushButton):
    def __init__(self, icon_name=None, tooltip="", parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.setObjectName("IconButton")
        self.setFixedSize(38, 38)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tooltip)
        if icon_name:
            self.setIcon(QIcon(icon_name))
            self.setIconSize(QSize(16, 16))

    def apply_theme(self, theme_manager):
        if not self.icon_name:
            return
        source = QIcon(self.icon_name).pixmap(QSize(32, 32))
        tinted = QPixmap(source.size())
        tinted.fill(Qt.transparent)
        painter = QPainter(tinted)
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.drawPixmap(0, 0, source)
        painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
        painter.fillRect(tinted.rect(), QColor(theme_manager.colors["button_icon_text"]))
        painter.end()
        self.setIcon(QIcon(tinted))


class CommandSearch(QFrame):
    def __init__(self, project_root, placeholder="Search clipboard", parent=None):
        super().__init__(parent)
        self.setObjectName("CommandSearch")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(8)
        icon = QLabel()
        icon.setFixedSize(18, 18)
        icon.setPixmap(
            QIcon(project_root + "/assets/icons/search.svg").pixmap(QSize(16, 16))
        )
        layout.addWidget(icon)
        self.input = QLineEdit()
        self.input.setObjectName("CommandSearchInput")
        self.input.setPlaceholderText(placeholder)
        self.input.setClearButtonEnabled(True)
        layout.addWidget(self.input, 1)
        hint = QLabel("Ctrl K")
        hint.setObjectName("ShortcutHint")
        layout.addWidget(hint)

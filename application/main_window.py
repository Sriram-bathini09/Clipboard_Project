import hashlib
import json
import os
import urllib.request
import keyring
from collections import Counter
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QBuffer, QIODevice, QSize, QPropertyAnimation, QEasingCurve, QObject, QThread, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap, QTextCursor, QKeySequence, QShortcut
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QGraphicsOpacityEffect
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from clipboard.content_detector import CATEGORY_COLORS, ClipboardItem
from database.database_manager import DatabaseManager
from settings.theme_manager import ThemeManager
from application.ui_components import ElevatedFrame, IconButton, CommandSearch, apply_elevation


KEYRING_SERVICE = "SmartClipboardManager"


class AIRequestWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, api_url, api_key, model, prompt, context):
        super().__init__()
        self.api_url = api_url
        self.api_key = api_key
        self.model = model
        self.prompt = prompt
        self.context = context

    def run(self):
        payload = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are a helpful clipboard productivity assistant."},
                {"role": "user", "content": self.prompt + self.context},
            ],
            "temperature": 0.3,
        }).encode("utf-8")
        request = urllib.request.Request(
            self.api_url,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                data = json.loads(response.read().decode("utf-8"))
            answer = data["choices"][0]["message"]["content"]
            self.finished.emit(answer)
        except json.JSONDecodeError as error:
            self.failed.emit(f"Invalid response from AI provider: {error}")
        except (OSError, KeyError, IndexError, TypeError) as error:
            self.failed.emit(f"AI request failed: {error}")


class Card(ElevatedFrame):
    def __init__(self, parent=None):
        super().__init__("card", parent)
        self.setObjectName("Card")


class MetricCard(Card):
    def __init__(self, label, value, icon, accent):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        top = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setObjectName("MetricIcon")
        icon_label.setStyleSheet(
            f"background: {accent}22; color: {accent}; border-radius: 10px;"
            "font-size: 17px; padding: 8px;"
        )
        top.addWidget(icon_label)
        top.addStretch()
        layout.addLayout(top)
        self.value_label = QLabel(str(value))
        self.value_label.setObjectName("MetricValue")
        layout.addWidget(self.value_label)
        title_label = QLabel(label)
        title_label.setObjectName("Subtitle")
        layout.addWidget(title_label)




class ClipCard(Card):
    def __init__(self, item, on_open, on_copy, on_pin, on_delete):
        super().__init__()
        self.item = item
        self.setCursor(Qt.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        top = QHBoxLayout()
        color = CATEGORY_COLORS.get(item.category, "#94A3B8")
        category = QLabel(item.category.upper())
        category.setStyleSheet(
            f"background: {color}20; color: {color}; border-radius: 6px;"
            "font-size: 9px; font-weight: 700; padding: 5px 7px;"
        )
        top.addWidget(category)
        top.addStretch()
        pin = QLabel("PINNED" if item.pinned else "")
        pin.setObjectName("Subtitle")
        top.addWidget(pin)
        layout.addLayout(top)

        if item.data_type == "image" and item.image_path and os.path.exists(item.image_path):
            preview = QLabel()
            preview.setFixedHeight(120)
            preview.setAlignment(Qt.AlignCenter)
            preview.setStyleSheet("background: #202637; border-radius: 8px")
            pixmap = QPixmap(item.image_path)
            preview.setPixmap(pixmap.scaled(240, 112, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            layout.addWidget(preview)
        else:
            content = QLabel(item.content[:150].replace("\n", " "))
            content.setWordWrap(True)
            content.setMinimumHeight(70)
            content.setStyleSheet("font-size: 12px;")
            layout.addWidget(content)

        meta = QLabel(item.timestamp)
        meta.setObjectName("Subtitle")
        layout.addWidget(meta)

        actions = QHBoxLayout()
        copy = QPushButton("Copy")
        copy.setObjectName("Secondary")
        copy.setObjectName("Secondary")
        pin_button = QPushButton("Unpin" if item.pinned else "Pin")
        pin_button.setObjectName("Active" if item.pinned else "Secondary")
        more = QPushButton("•••")
        more.setObjectName("IconButton")
        copy.clicked.connect(lambda: on_copy(item))
        pin_button.clicked.connect(lambda: on_pin(item))
        more.clicked.connect(lambda: on_delete(item))
        actions.addWidget(copy)
        actions.addWidget(pin_button)
        actions.addStretch()
        actions.addWidget(more)
        layout.addLayout(actions)

        self.mousePressEvent = lambda event: on_open(item)


class PreviewPanel(Card):
    def __init__(self, copy_callback, pin_callback, delete_callback):
        super().__init__()
        self.setObjectName("Preview")
        self.item = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)

        self.category = QLabel("NO SELECTION")
        self.category.setObjectName("Subtitle")
        layout.addWidget(self.category)
        self.title = QLabel("Select a clip")
        self.title.setObjectName("SectionTitle")
        layout.addWidget(self.title)
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        layout.addWidget(self.preview, 1)
        self.image_preview = QLabel()
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setMinimumHeight(180)
        self.image_preview.hide()
        layout.addWidget(self.image_preview)
        self.stats = QLabel("")
        self.stats.setObjectName("Subtitle")
        layout.addWidget(self.stats)

        actions = QHBoxLayout()
        copy = QPushButton("Copy")
        copy.clicked.connect(lambda: copy_callback(self.item) if self.item else None)
        self.pin_button = QPushButton("Pin")
        self.pin_button.setObjectName("Secondary")
        self.pin_button.clicked.connect(lambda: pin_callback(self.item) if self.item else None)
        delete = QPushButton("Delete")
        delete.setObjectName("Danger")
        delete.clicked.connect(lambda: delete_callback(self.item) if self.item else None)
        actions.addWidget(copy)
        actions.addWidget(self.pin_button)
        actions.addWidget(delete)
        layout.addLayout(actions)

    def show_item(self, item):
        self.item = item
        self.category.setText(item.category.upper())
        self.title.setText(item.timestamp)
        self.pin_button.setText("Unpin" if item.pinned else "Pin")
        self.pin_button.setObjectName("Active" if item.pinned else "Secondary")
        self.pin_button.style().unpolish(self.pin_button)
        self.pin_button.style().polish(self.pin_button)
        if item.data_type == "image" and item.image_path and os.path.exists(item.image_path):
            self.preview.hide()
            pixmap = QPixmap(item.image_path)
            self.image_preview.setPixmap(pixmap.scaled(300, 260, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.image_preview.show()
            self.stats.setText("Image • " + item.content)
        else:
            self.image_preview.hide()
            self.preview.show()
            self.preview.setPlainText(item.content)
            words = len(item.content.split())
            self.stats.setText(f"{len(item.content)} characters • {words} words")

    def clear(self):
        self.item = None
        self.category.setText("NO SELECTION")
        self.title.setText("Select a clip")
        self.preview.setPlainText("")
        self.preview.show()
        self.image_preview.hide()
        self.stats.setText("")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.repository = DatabaseManager()
        self.settings_file = os.path.join(
            self.project_root,
            "storage",
            "application_data",
            "app_settings.json",
        )
        self.settings = self.load_settings()
        self.theme_manager = ThemeManager(self.settings.get("theme", "Dark"))
        self.monitoring = bool(self.settings.get("monitoring", True))
        self.selected_item = None
        self.collapsed = False
        self.ai_conversation = []
        self.ai_thread = None
        self.ai_worker = None

        self.setWindowTitle("Smart Clipboard Manager")
        self.resize(1280, 760)
        self.setMinimumSize(980, 620)
        self.setStyleSheet(self.theme_manager.stylesheet())

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.setCentralWidget(root)

        self.page_names = [
            "Dashboard",
            "Clipboard",
            "Images",
            "AI Assistant",
            "Analytics",
            "Favorites",
            "Settings",
        ]
        self.pages = QStackedWidget()
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        root_layout.addWidget(content, 1)
        dashboard = self.build_dashboard()
        setattr(dashboard, "page_name", "Dashboard")
        self.pages.addWidget(dashboard)
        clipboard_page = self.build_clip_page("Clipboard", "Search and manage clipboard history")
        setattr(clipboard_page, "page_name", "Clipboard")
        self.pages.addWidget(clipboard_page)
        image_page = self.build_clip_page("Images", "Stored images from your clipboard", "Image")
        setattr(image_page, "page_name", "Images")
        self.pages.addWidget(image_page)
        ai_page = self.build_ai()
        setattr(ai_page, "page_name", "AI Assistant")
        self.pages.addWidget(ai_page)
        analytics_page = self.build_analytics()
        setattr(analytics_page, "page_name", "Analytics")
        self.pages.addWidget(analytics_page)
        favorites_page = self.build_clip_page("Favorites", "Pinned clipboard items", favorites=True)
        setattr(favorites_page, "page_name", "Favorites")
        self.pages.addWidget(favorites_page)
        settings_page = self.build_settings()
        setattr(settings_page, "page_name", "Settings")
        self.pages.addWidget(settings_page)

        self.sidebar = self.build_sidebar()
        root_layout.insertWidget(0, self.sidebar)
        self.navbar = self.build_navbar()
        content_layout.addWidget(self.navbar)
        content_layout.addWidget(self.pages, 1)

        self.statusBar().showMessage("Monitoring active" if self.monitoring else "Monitoring paused")
        self.monitor_timer = QTimer(self)
        self.monitor_timer.timeout.connect(self.monitor_clipboard)
        interval = int(self.settings.get("monitor_interval", 800))
        self.monitor_timer.start(max(300, interval))
        self.last_clipboard = QApplication.clipboard().text()
        self.refresh_all()
        self.load_ai_conversation()
        for frame in self.findChildren(ElevatedFrame):
            frame.apply_theme(self.theme_manager)
        for icon_button in self.findChildren(IconButton):
            icon_button.apply_theme(self.theme_manager)
        if hasattr(self, "navbar_theme_button"):
            theme_icon = "moon.svg" if self.theme_manager.is_dark() else "sun.svg"
            self.navbar_theme_button.icon_name = self.asset_path("icons", theme_icon)
            self.navbar_theme_button.apply_theme(self.theme_manager)
        apply_elevation(self.sidebar, self.theme_manager.elevation("sidebar"))
        apply_elevation(self.navbar, self.theme_manager.elevation("popover"))
        self.install_keyboard_shortcuts()

    def load_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r", encoding="utf-8") as file:
                    settings = json.load(file)
                    settings.pop("ai_key", None)
                    return settings
            except (OSError, json.JSONDecodeError):
                pass
        return {
            "monitoring": True,
            "monitor_interval": 800,
            "history_limit": 500,
            "theme": "Dark",
        }

    def save_settings(self):
        try:
            safe_settings = dict(self.settings)
            safe_settings.pop("ai_key", None)
            with open(self.settings_file, "w", encoding="utf-8") as file:
                json.dump(safe_settings, file, indent=2)
        except OSError as error:
            QMessageBox.warning(self, "Settings", f"Could not save settings:\n{error}")

    def apply_theme(self, theme_name):
        stylesheet = self.theme_manager.set_theme(theme_name)
        self.setStyleSheet(stylesheet)
        for widget in self.findChildren(QWidget):
            widget.style().unpolish(widget)
            widget.style().polish(widget)
            widget.update()
        for icon_button in self.findChildren(IconButton):
            icon_button.apply_theme(self.theme_manager)
        if hasattr(self, "navbar_theme_button"):
            theme_icon = "moon.svg" if self.theme_manager.is_dark() else "sun.svg"
            self.navbar_theme_button.icon_name = self.asset_path("icons", theme_icon)
            self.navbar_theme_button.apply_theme(self.theme_manager)
        for frame in self.findChildren(ElevatedFrame):
            frame.apply_theme(self.theme_manager)
        if hasattr(self, "sidebar"):
            apply_elevation(self.sidebar, self.theme_manager.elevation("sidebar"))
        if hasattr(self, "navbar"):
            apply_elevation(self.navbar, self.theme_manager.elevation("popover"))
        self.settings["theme"] = theme_name
        self.save_settings()
        self.sync_theme_buttons()

    def sync_theme_buttons(self):
        if not hasattr(self, "theme_buttons"):
            return
        active = self.settings.get("theme", "Dark")
        for name, button in self.theme_buttons.items():
            button.setChecked(name == active)

    def asset_path(self, *parts):
        return os.path.join(self.project_root, "assets", *parts)

    def build_navbar(self):
        navbar = QFrame()
        navbar.setObjectName("Navbar")
        navbar.setFixedHeight(64)
        layout = QHBoxLayout(navbar)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(10)

        sidebar_toggle = IconButton(
            self.asset_path("icons", "panel-left.svg"),
            "Collapse sidebar",
        )
        sidebar_toggle.clicked.connect(self.toggle_sidebar)
        layout.addWidget(sidebar_toggle)

        logo = QLabel()
        logo.setFixedSize(32, 32)
        logo.setAlignment(Qt.AlignCenter)
        logo.setToolTip("Smart Clipboard Manager")
        logo_path = self.asset_path("logo.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            logo.setPixmap(pixmap.scaled(
                32,
                32,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            ))
        layout.addWidget(logo)

        title = QLabel("Smart Clipboard")
        title.setObjectName("NavbarTitle")
        layout.addWidget(title)
        layout.addSpacing(8)

        command = CommandSearch(self.project_root, "Search clipboard")
        command.setFixedWidth(320)
        command.input._command_search = True
        command.input.textChanged.connect(lambda text: self.open_global_search(text))
        layout.addWidget(command, 1)

        theme_icon = "moon.svg" if self.theme_manager.is_dark() else "sun.svg"
        theme_button = IconButton(
            self.asset_path("icons", theme_icon),
            "Toggle light/dark theme",
        )
        theme_button.clicked.connect(self.toggle_theme)
        self.navbar_theme_button = theme_button
        layout.addWidget(theme_button)

        bell = IconButton(
            self.asset_path("icons", "bell.svg"),
            "Notifications",
        )
        bell.clicked.connect(lambda: self.navigate(6))
        layout.addWidget(bell)

        settings = IconButton(
            self.asset_path("icons", "settings.svg"),
            "Settings",
        )
        settings.clicked.connect(lambda: self.navigate(6))
        layout.addWidget(settings)
        return navbar

    def install_keyboard_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self.focus_global_search)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.focus_global_search)
        QShortcut(QKeySequence("Ctrl+C"), self, activated=lambda: self.copy_item(self.selected_item))
        QShortcut(QKeySequence("Ctrl+P"), self, activated=lambda: self.toggle_pin(self.selected_item))
        QShortcut(QKeySequence("Ctrl+D"), self, activated=lambda: self.delete_item(self.selected_item))
        QShortcut(QKeySequence("Ctrl+Shift+L"), self, activated=self.toggle_theme)

    def focus_global_search(self):
        dashboard = self.pages.widget(0)
        for line_edit in dashboard.findChildren(QLineEdit):
            if hasattr(line_edit, "_command_search"):
                line_edit.setFocus()
                line_edit.selectAll()
                return
        self.navigate(1)
        clip_search = getattr(self.pages.widget(1), "search", None)
        if clip_search:
            clip_search.setFocus()
            clip_search.selectAll()

    def toggle_theme(self):
        new_theme = "Light" if self.theme_manager.is_dark() else "Dark"
        self.apply_theme(new_theme)

    def build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setMinimumWidth(224)
        sidebar.setMaximumWidth(224)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.setSpacing(4)

        brand_row = QHBoxLayout()
        logo = QLabel("C")
        logo.setFixedSize(38, 38)
        logo.setAlignment(Qt.AlignCenter)
        logo.setStyleSheet(
            "background: #8B5CF6; color: white; border-radius: 11px;"
            "font-size: 16px; font-weight: 800;"
        )
        brand = QLabel("Smart Clipboard")
        brand.setStyleSheet("font-size: 13px; font-weight: 700;")
        self.brand_label = brand
        version = QLabel("  2.0")
        version.setObjectName("Subtitle")
        version.setStyleSheet("border-radius: 6px; padding: 3px 6px;")
        self.version_label = version
        brand_row.addWidget(logo)
        brand_row.addWidget(brand)
        brand_row.addWidget(version)
        brand_row.addStretch()
        layout.addLayout(brand_row)
        layout.addSpacing(18)

        workspace_label = QLabel("WORKSPACE")
        workspace_label.setStyleSheet(
            "color: #646D82; font-size: 9px; font-weight: 700;"
            "padding: 10px 12px 5px 12px;"
        )
        layout.addWidget(workspace_label)
        self.nav_buttons = []
        dashboard = QPushButton("Dashboard")
        dashboard.setObjectName("Nav")
        dashboard.setCheckable(True)
        dashboard.setChecked(True)
        dashboard.setProperty("fullName", "Dashboard")
        dashboard.setIcon(QIcon(os.path.join(self.project_root, "assets", "icons", "dashboard.svg")))
        dashboard.setIconSize(QSize(16, 16))
        dashboard.clicked.connect(lambda: self.navigate(0))
        layout.addWidget(dashboard)
        self.nav_buttons.append(dashboard)

        layout.addStretch()
        nav_items = (
            ("Clipboard", "☷", 1),
            ("Images", "▧", 2),
            ("AI Assistant", "✦", 3),
            ("Analytics", "⌁", 4),
            ("Favorites", "☆", 5),
        )
        for label, icon, index in nav_items:
            button = QPushButton(f"  {label}")
            button.setObjectName("Nav")
            button.setCheckable(True)
            button.setProperty("fullName", label)
            button.setIcon(QIcon())
            button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            layout.insertWidget(layout.count() - 1, button)
            self.nav_buttons.append(button)

        settings_button = QPushButton("  Settings")
        settings_button.setObjectName("Nav")
        settings_button.setCheckable(True)
        settings_button.setIcon(
            QIcon(os.path.join(self.project_root, "assets", "icons", "settings.svg"))
        )
        settings_button.setIconSize(QSize(16, 16))
        settings_button.setProperty("fullName", "Settings")
        settings_button.clicked.connect(lambda: self.navigate(6))
        layout.addWidget(settings_button)
        self.nav_buttons.append(settings_button)

        self.monitor_label = QLabel("●  Monitoring")
        self.monitor_label.setStyleSheet("color: #35C98B; border-radius: 8px; padding: 8px 10px;")
        layout.addWidget(self.monitor_label)

        profile = QFrame()
        profile_layout = QHBoxLayout(profile)
        profile_layout.setContentsMargins(8, 8, 8, 8)
        avatar = QLabel("U")
        avatar.setFixedSize(32, 32)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setObjectName("IconButton")
        profile_layout.addWidget(avatar)
        self.profile_name = QLabel("Local workspace")
        profile_layout.addWidget(self.profile_name)
        profile_layout.addStretch()
        layout.addWidget(profile)

        collapse = QPushButton("Collapse sidebar")
        collapse.setObjectName("Secondary")
        collapse.setIcon(QIcon(os.path.join(self.project_root, "assets", "icons", "panel-left.svg")))
        collapse.setIconSize(QSize(16, 16))
        collapse.clicked.connect(self.toggle_sidebar)
        self.collapse_button = collapse
        layout.addWidget(collapse)
        return sidebar

    def toggle_sidebar(self):
        self.collapsed = not self.collapsed
        target_width = 72 if self.collapsed else 224
        animation = QPropertyAnimation(self.sidebar, b"maximumWidth", self.sidebar)
        animation.setDuration(220)
        animation.setEasingCurve(QEasingCurve.InOutCubic)
        animation.setStartValue(self.sidebar.width())
        animation.setEndValue(target_width)
        animation.start()
        self._sidebar_animation = animation
        self.sidebar.setMinimumWidth(target_width)
        for button in self.nav_buttons:
            button.setText("" if self.collapsed else f"  {button.property('fullName')}")
        self.brand_label.setVisible(not self.collapsed)
        self.version_label.setVisible(not self.collapsed)
        self.profile_name.setVisible(not self.collapsed)
        self.collapse_button.setText("›" if self.collapsed else "‹  Collapse sidebar")

    def navigate(self, index):
        if 0 <= index < self.pages.count():
            self.pages.setCurrentIndex(index)
            for i, button in enumerate(self.nav_buttons):
                button.setChecked(i == index)
            self.refresh_all()

    def open_global_search(self, text):
        if not text:
            return
        clipboard_page = self.pages.widget(1)
        clipboard_page.search.setText(text)
        self.navigate(1)

    def page_header(self, title, subtitle):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        title_label = QLabel(title)
        title_label.setObjectName("PageTitle")
        layout.addWidget(title_label)
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("PageSubtitle")
        layout.addWidget(subtitle_label)
        return widget

    def build_dashboard(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        top = QHBoxLayout()
        top.addWidget(self.page_header("Good afternoon", "Your clipboard activity at a glance"))
        top.addStretch()
        layout.addLayout(top)

        items = self.repository.get_all()
        counts = Counter(item.category for item in items)
        text_count = sum(item.category in ("Text", "Short Text") for item in items)
        metrics = QHBoxLayout()
        specs = (
            ("Total Clips", len(items), "⌘", "#8B5CF6"),
            ("Text Items", text_count, "T", "#22C55E"),
            ("Images", sum(item.data_type == "image" for item in items), "▧", "#F59E0B"),
            ("Links", counts.get("URL", 0), "↗", "#3B82F6"),
            ("Code", counts.get("Code", 0), "</>", "#EC4899"),
            ("Favorites", sum(item.pinned for item in items), "★", "#FBBF24"),
        )
        self.dashboard_metrics = {}
        for label, value, icon, accent in specs:
            card = MetricCard(label, value, icon, accent)
            self.dashboard_metrics[label] = card
            metrics.addWidget(card)
        layout.addLayout(metrics)

        lower = QHBoxLayout()
        recent_card = Card()
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(16, 16, 16, 16)
        recent_title = QLabel("Recent Activity")
        recent_title.setObjectName("SectionTitle")
        recent_layout.addWidget(recent_title)
        self.dashboard_recent = QListWidget()
        self.dashboard_recent.setStyleSheet("QListWidget { background: transparent; border: none; }")
        recent_layout.addWidget(self.dashboard_recent, 1)
        lower.addWidget(recent_card, 3)

        insights_card = Card()
        insights_layout = QVBoxLayout(insights_card)
        insights_layout.setContentsMargins(16, 16, 16, 16)
        insights_title = QLabel("AI Insights")
        insights_title.setObjectName("SectionTitle")
        insights_layout.addWidget(insights_title)
        self.dashboard_insight = QLabel("No clipboard insights yet.")
        self.dashboard_insight.setObjectName("Subtitle")
        self.dashboard_insight.setWordWrap(True)
        insights_layout.addWidget(self.dashboard_insight)
        insights_layout.addStretch()
        ai_button = QPushButton("Open AI Assistant")
        ai_button.setObjectName("Primary")
        ai_button.clicked.connect(lambda: self.navigate(3))
        insights_layout.addWidget(ai_button)
        lower.addWidget(insights_card, 1)
        layout.addLayout(lower, 1)
        return page

    def build_clip_page(self, title, subtitle, category=None, favorites=False):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        layout.addWidget(self.page_header(title, subtitle))

        toolbar = QHBoxLayout()
        search = QLineEdit()
        search.setPlaceholderText("Search clips")
        category_filter = QComboBox()
        category_filter.addItems(["All", "Text", "Short Text", "URL", "Code", "Email", "Phone", "Number", "Image"])
        if category:
            category_filter.setCurrentText("Image" if category == "Image" else category)
        category_filter.setEnabled(category is None)
        sort = QComboBox()
        sort.addItems(["Newest", "Oldest", "Favorites"])
        toolbar.addWidget(search, 1)
        toolbar.addWidget(category_filter)
        toolbar.addWidget(sort)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Horizontal)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        grid = QGridLayout(scroll_widget)
        grid.setContentsMargins(0, 0, 12, 0)
        grid.setSpacing(12)
        scroll.setWidget(scroll_widget)
        splitter.addWidget(scroll)

        preview = PreviewPanel(self.copy_item, self.toggle_pin, self.delete_item)
        splitter.addWidget(preview)
        splitter.setSizes([820, 360])
        layout.addWidget(splitter, 1)

        page.search = search
        page.category_filter = category_filter
        page.sort = sort
        page.fixed_category = category
        page.favorites = favorites
        page.grid = grid
        page.preview = preview
        search.textChanged.connect(lambda: self.refresh_clip_page(page))
        category_filter.currentTextChanged.connect(lambda: self.refresh_clip_page(page))
        sort.currentTextChanged.connect(lambda: self.refresh_clip_page(page))
        return page

    def refresh_clip_page(self, page):
        while page.grid.count():
            child = page.grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        items = self.repository.get_all()
        query = page.search.text().strip().lower()
        category = page.fixed_category or page.category_filter.currentText()
        if category and category != "All":
            items = [item for item in items if item.category == category or (category == "Text" and item.category == "Short Text")]
        if page.fixed_category == "Image":
            items = [item for item in items if item.data_type == "image"]
        if page.favorites:
            items = [item for item in items if item.pinned]
        if query:
            items = [item for item in items if query in item.content.lower()]
        sort = page.sort.currentText()
        if sort == "Oldest":
            items = list(reversed(items))
        elif sort == "Favorites":
            items = sorted(items, key=lambda item: not item.pinned)

        if not items:
            empty = QLabel("No clipboard items match this view.")
            empty.setObjectName("Subtitle")
            empty.setAlignment(Qt.AlignCenter)
            empty.setMinimumHeight(180)
            page.grid.addWidget(empty, 0, 0)
            page.preview.clear()
            return

        columns = 2 if self.width() < 1200 else 3
        for index, item in enumerate(items):
            card = ClipCard(
                item,
                lambda selected: (self.select_clip(selected, page.preview), page.preview.show_item(selected)),
                self.copy_item,
                self.toggle_pin,
                self.delete_item,
            )
            page.grid.addWidget(card, index // columns, index % columns)

    def select_clip(self, item, preview):
        self.selected_item = item
        preview.show_item(item)

    def build_ai(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)

        left = Card()
        left.setFixedWidth(220)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 12, 12, 12)
        left_layout.addWidget(QLabel("Conversations"))
        new_chat = QPushButton("+ New chat")
        new_chat.setObjectName("Secondary")
        new_chat.clicked.connect(self.start_new_ai_chat)
        left_layout.addWidget(new_chat)
        left_layout.addStretch()
        layout.addWidget(left)

        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(12, 0, 12, 0)
        center_layout.addWidget(self.page_header("AI Assistant", "Use a configured OpenAI-compatible backend"))
        prompts = QHBoxLayout()
        for prompt in ("Summarize Text", "Explain Code", "Rewrite Professionally"):
            button = QPushButton(prompt)
            button.setObjectName("Secondary")
            button.clicked.connect(lambda checked=False, p=prompt: self.ai_input.setText(p + ": "))
            prompts.addWidget(button)
        center_layout.addLayout(prompts)

        self.ai_messages = QTextEdit()
        self.ai_messages.setReadOnly(True)
        center_layout.addWidget(self.ai_messages, 1)
        input_row = QHBoxLayout()
        self.ai_input = QLineEdit()
        self.ai_input.setPlaceholderText("Ask about your selected clipboard...")
        send = QPushButton("Send")
        send.setObjectName("Primary")
        self.ai_send_button = send
        send.clicked.connect(self.send_ai_request)
        self.ai_input.returnPressed.connect(self.send_ai_request)
        input_row.addWidget(self.ai_input, 1)
        input_row.addWidget(send)
        center_layout.addLayout(input_row)
        layout.addWidget(center, 1)

        context = PreviewPanel(self.copy_item, self.toggle_pin, self.delete_item)
        context.setFixedWidth(300)
        layout.addWidget(context)
        page.context = context
        return page

    def send_ai_request(self):
        prompt = self.ai_input.text().strip()
        if not prompt:
            return
        api_url = self.settings.get("ai_url", "").strip()
        api_key = (
            os.environ.get("SMART_CLIPBOARD_AI_API_KEY")
            or keyring.get_password(KEYRING_SERVICE, "ai_api_key")
            or ""
        ).strip()
        model = self.settings.get("ai_model", "").strip()
        if not api_url or not api_key or not model:
            QMessageBox.information(
                self,
                "AI not configured",
                "Set SMART_CLIPBOARD_AI_API_KEY in your environment, or enter the key in Settings.\n"
                "Configure an OpenAI-compatible API URL and model too.",
            )
            return
        context = ""
        if self.selected_item:
            consent = QMessageBox.question(
                self,
                "Send clipboard content?",
                "This request will send the selected clipboard item to the configured AI provider. Continue?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if consent != QMessageBox.Yes:
                self.statusBar().showMessage("AI request cancelled")
                return
            context = "\n\nClipboard context:\n" + self.selected_item.content[:4000]
        self.ai_messages.append(f"<b>You:</b> {prompt}")
        self.ai_input.clear()
        self.statusBar().showMessage("Sending AI request...")
        self.ai_conversation.append({"role": "user", "content": prompt})

        self.ai_thread = QThread(self)
        self.ai_worker = AIRequestWorker(api_url, api_key, model, prompt, context)
        self.ai_worker.moveToThread(self.ai_thread)
        self.ai_thread.started.connect(self.ai_worker.run)
        self.ai_worker.finished.connect(self._on_ai_finished)
        self.ai_worker.failed.connect(self._on_ai_failed)
        self.ai_worker.finished.connect(self.ai_thread.quit)
        self.ai_worker.failed.connect(self.ai_thread.quit)
        self.ai_thread.start()
        self.ai_send_button.setEnabled(False)
        self.ai_messages.append("<i>AI is typing…</i>")

    def _on_ai_finished(self, answer):
        if hasattr(self, "ai_send_button"):
            self.ai_send_button.setEnabled(True)
        self._remove_typing_indicator()
        self.ai_messages.append(f"<b>AI:</b> {answer}")
        self.ai_conversation.append({"role": "assistant", "content": answer})
        self.statusBar().showMessage("AI response received")
        self._save_ai_conversation()

    def _on_ai_failed(self, message):
        if hasattr(self, "ai_send_button"):
            self.ai_send_button.setEnabled(True)
        self._remove_typing_indicator()
        self.ai_messages.append(f"<b>Error:</b> {message}")
        self.statusBar().showMessage("AI request failed")

    def _save_ai_conversation(self):
        path = os.path.join(
            self.project_root,
            "storage",
            "application_data",
            "ai_conversations.json",
        )
        try:
            with open(path, "w", encoding="utf-8") as file:
                json.dump(self.ai_conversation, file, indent=2)
        except OSError as error:
            self.statusBar().showMessage(f"Could not save conversation: {error}")

    def _remove_typing_indicator(self):
        if not hasattr(self, "ai_messages"):
            return
        cursor = self.ai_messages.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.select(QTextCursor.BlockUnderCursor)
        if "AI is typing" in cursor.selectedText():
            cursor.removeSelectedText()
            cursor.deletePreviousChar()

    def start_new_ai_chat(self):
        self.ai_conversation = []
        self.ai_messages.clear()
        self.ai_input.clear()
        self.statusBar().showMessage("New AI conversation started")

    def load_ai_conversation(self):
        path = os.path.join(
            self.project_root,
            "storage",
            "application_data",
            "ai_conversations.json",
        )
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                conversation = json.load(file)
            if not isinstance(conversation, list):
                return
            self.ai_conversation = conversation
            for message in conversation:
                role = "You" if message.get("role") == "user" else "AI"
                self.ai_messages.append(
                    f"<b>{role}:</b> {message.get('content', '')}"
                )
        except (OSError, json.JSONDecodeError):
            self.statusBar().showMessage("Could not load saved AI conversation")

    def build_analytics(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        layout.addWidget(self.page_header("Analytics", "Real usage from your local clipboard history"))
        items = self.repository.get_all()
        counts = Counter(item.category for item in items)

        cards = QHBoxLayout()
        cards.addWidget(MetricCard("Total Activity", len(items), "⌁", "#8B5CF6"))
        cards.addWidget(MetricCard("Favorites", sum(item.pinned for item in items), "★", "#FBBF24"))
        cards.addWidget(MetricCard("Categories", len(counts), "◫", "#3B82F6"))
        layout.addLayout(cards)
        self.analytics_metric_cards = cards
        self.analytics_category_card = Card()
        chart_layout = QVBoxLayout(self.analytics_category_card)
        chart_layout.setContentsMargins(18, 18, 18, 18)
        chart_layout.setObjectName("CategoryChart")
        layout.addWidget(self.analytics_category_card, 1)
        self.analytics_chart_layout = chart_layout
        self.refresh_analytics_chart()
        return page

    def refresh_analytics_chart(self):
        if not hasattr(self, "analytics_chart_layout"):
            return
        layout = self.analytics_chart_layout
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
            elif child.layout():
                while child.layout().count():
                    nested = child.layout().takeAt(0)
                    if nested.widget():
                        nested.widget().deleteLater()
        layout.addWidget(QLabel("Category Distribution"))
        items = self.repository.get_all()
        counts = Counter(item.category for item in items)
        for category, count in counts.most_common(8):
            row = QHBoxLayout()
            name = QLabel(category)
            name.setFixedWidth(90)
            bar = QFrame()
            bar.setFixedHeight(10)
            maximum = max(counts.values()) if counts else 1
            bar.setFixedWidth(max(20, int(420 * count / maximum)))
            bar.setStyleSheet(f"background: {CATEGORY_COLORS.get(category, '#94A3B8')}; border-radius: 5px")
            row.addWidget(name)
            row.addWidget(bar)
            row.addWidget(QLabel(str(count)))
            row.addStretch()
            layout.addLayout(row)
        layout.addStretch()

    def settings_row(self, title, description, control):
        card = QFrame()
        card.setObjectName("SettingsCard")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        text = QVBoxLayout()
        label = QLabel(title)
        label.setStyleSheet("font-weight: 700")
        subtitle = QLabel(description)
        subtitle.setObjectName("Subtitle")
        text.addWidget(label)
        text.addWidget(subtitle)
        layout.addLayout(text, 1)
        layout.addWidget(control)
        return card

    def build_settings(self):
        page = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        layout.addWidget(self.page_header("Settings", "General and clipboard preferences"))

        layout.addWidget(QLabel("GENERAL"))
        startup = QCheckBox("Launch at system startup")
        startup.setChecked(bool(self.settings.get("startup", False)))
        startup.toggled.connect(lambda value: self.update_setting("startup", value))
        layout.addWidget(self.settings_row("Startup", "Open Smart Clipboard Manager automatically", startup))

        monitoring = QCheckBox()
        monitoring.setChecked(self.monitoring)
        monitoring.toggled.connect(self.set_monitoring)
        layout.addWidget(self.settings_row("Clipboard monitoring", "Capture new text and images automatically", monitoring))

        layout.addWidget(QLabel("APPEARANCE"))
        theme_row = QWidget()
        theme_layout = QHBoxLayout(theme_row)
        theme_layout.setContentsMargins(0, 0, 0, 0)
        theme_layout.setSpacing(8)
        self.theme_buttons = {}
        theme_name = self.settings.get("theme", "Dark")
        for name in ("Dark", "Light", "System"):
            button = QPushButton(name if name != "System" else "System Default")
            button.setObjectName("Secondary")
            button.setCheckable(True)
            button.setChecked(theme_name == name)
            button.clicked.connect(
                lambda checked=False, selected=name: self.apply_theme(selected)
            )
            theme_layout.addWidget(button)
            self.theme_buttons[name] = button
        theme_layout.addStretch()
        layout.addWidget(self.settings_row("Theme", "Change the complete application appearance", theme_row))

        layout.addWidget(QLabel("CLIPBOARD PREFERENCES"))
        interval = QComboBox()
        interval.addItems(["500 ms", "800 ms", "1000 ms", "2000 ms"])
        interval.setCurrentText(f"{int(self.settings.get('monitor_interval', 800))} ms")
        interval.currentTextChanged.connect(self.set_monitor_interval)
        layout.addWidget(self.settings_row("Monitoring interval", "How often the clipboard is checked", interval))

        limit = QComboBox()
        limit.addItems(["100", "500", "1000", "5000"])
        limit.setCurrentText(str(self.settings.get("history_limit", 500)))
        limit.currentTextChanged.connect(lambda value: self.update_setting("history_limit", int(value)))
        layout.addWidget(self.settings_row("History limit", "Maximum number of clipboard records", limit))

        notifications = QCheckBox()
        notifications.setChecked(bool(self.settings.get("notifications", True)))
        notifications.toggled.connect(lambda value: self.update_setting("notifications", value))
        layout.addWidget(QLabel("NOTIFICATIONS"))
        layout.addWidget(self.settings_row("Notifications", "Show status and action confirmations", notifications))

        layout.addWidget(QLabel("AI PREFERENCES"))
        ai_url = QLineEdit(self.settings.get("ai_url", ""))
        ai_url.setPlaceholderText("https://api.openai.com/v1/chat/completions")
        ai_url.textChanged.connect(lambda value: self.update_setting("ai_url", value))
        layout.addWidget(self.settings_row("API endpoint", "OpenAI-compatible chat completions URL", ai_url))
        ai_key = QLineEdit(keyring.get_password(KEYRING_SERVICE, "ai_api_key") or "")
        ai_key.setEchoMode(QLineEdit.Password)
        ai_key.setPlaceholderText("API key")
        ai_key.textChanged.connect(
            lambda value: keyring.set_password(KEYRING_SERVICE, "ai_api_key", value)
        )
        layout.addWidget(self.settings_row("API key", "Stored securely in the system keyring", ai_key))
        ai_model = QLineEdit(self.settings.get("ai_model", ""))
        ai_model.setPlaceholderText("gpt-4o-mini")
        ai_model.textChanged.connect(lambda value: self.update_setting("ai_model", value))
        layout.addWidget(self.settings_row("Model", "Backend model identifier", ai_model))

        layout.addWidget(QLabel("PRIVACY & SECURITY"))
        local_storage = QLabel("Clipboard history is stored locally in SQLite.")
        local_storage.setWordWrap(True)
        layout.addWidget(self.settings_row("Privacy", "No cloud synchronization is enabled", local_storage))

        layout.addWidget(QLabel("STORAGE"))
        database_path = QLabel(os.path.join(self.project_root, "storage", "application_data"))
        database_path.setWordWrap(True)
        layout.addWidget(self.settings_row("Application storage", "Local database and settings location", database_path))

        layout.addWidget(QLabel("ABOUT APPLICATION"))
        layout.addWidget(
            self.settings_row(
                "Smart Clipboard Manager",
                "Version 2.0 • Local-first desktop application",
                QLabel("PySide6"),
            )
        )
        layout.addStretch()
        scroll.setWidget(content)
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(scroll)
        return page

    def build_privacy(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        layout.addWidget(self.page_header("Privacy & Security", "Local-first controls"))
        for title, description in (
            ("Local SQLite storage", "Clipboard records remain in the local clipboard_manager.db file."),
            ("No automatic cloud sync", "Data is not uploaded unless you configure and use the AI backend."),
            ("Sensitive content", "Review and delete clipboard records at any time."),
        ):
            card = Card()
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(16, 12, 16, 12)
            label = QLabel(title)
            label.setStyleSheet("font-weight: 700")
            subtitle = QLabel(description)
            subtitle.setObjectName("Subtitle")
            card_layout.addWidget(label)
            card_layout.addWidget(subtitle)
            layout.addWidget(card)
        layout.addStretch()
        return page

    def update_setting(self, key, value):
        self.settings[key] = value
        self.save_settings()

    def set_monitoring(self, enabled):
        self.monitoring = enabled
        self.update_setting("monitoring", enabled)
        self.monitor_label.setText("●  Monitoring" if enabled else "○  Paused")
        self.monitor_label.setStyleSheet(
            "color: #22C55E; background: #151A20; border-radius: 8px; padding: 8px 10px;"
            if enabled else
            "color: #94A3B8; background: #151A20; border-radius: 8px; padding: 8px 10px;"
        )
        self.statusBar().showMessage("Monitoring active" if enabled else "Monitoring paused")

    def toggle_monitoring(self):
        self.set_monitoring(not self.monitoring)

    def set_monitor_interval(self, value):
        milliseconds = int(value.replace(" ms", "").strip())
        self.update_setting("monitor_interval", milliseconds)
        self.monitor_timer.start(milliseconds)

    def monitor_clipboard(self):
        if not self.monitoring:
            return
        clipboard = QApplication.clipboard()
        mime = clipboard.mimeData()
        if mime.hasImage():
            pixmap = clipboard.pixmap()
            if not pixmap.isNull():
                buffer = QBuffer()
                buffer.open(QIODevice.WriteOnly)
                if pixmap.save(buffer, "PNG"):
                    image_bytes = bytes(buffer.data())
                    digest = hashlib.sha1(image_bytes).hexdigest()[:12]
                    image_dir = os.path.join(self.project_root, "storage", "clipboard_images")
                    os.makedirs(image_dir, exist_ok=True)
                    path = os.path.join(image_dir, digest + ".png")
                    if not os.path.exists(path):
                        pixmap.save(path, "PNG")
                    if not any(item.data_type == "image" and item.image_path == path for item in self.repository.get_all()):
                        item = ClipboardItem(
                            f"{pixmap.width()} x {pixmap.height()} image",
                            data_type="image",
                            image_path=path,
                            category="Image",
                        )
                        self.repository.add(item)
                        self.statusBar().showMessage("Image added to clipboard history")
                        self.refresh_all()
                    return
        text = clipboard.text()
        if not text or text == self.last_clipboard:
            return
        self.last_clipboard = text
        if any(item.data_type == "text" and item.content == text for item in self.repository.get_all()):
            return
        self.repository.add(ClipboardItem(text))
        self.statusBar().showMessage("New clip captured")
        self.refresh_all()

    def refresh_all(self):
        items = self.repository.get_all()
        limit = int(self.settings.get("history_limit", 500))
        if len(items) > limit:
            pinned = [item for item in items if item.pinned]
            unpinned = [item for item in items if not item.pinned]
            keep = (pinned + unpinned)[:limit]
            self.repository.replace_all(keep)
            items = keep

        counts = Counter(item.category for item in items)
        text_count = sum(item.category in ("Text", "Short Text") for item in items)
        if hasattr(self, "dashboard_metrics"):
            values = {
                "Total Clips": len(items),
                "Text Items": text_count,
                "Images": sum(item.data_type == "image" for item in items),
                "Links": counts.get("URL", 0),
                "Code": counts.get("Code", 0),
                "Favorites": sum(item.pinned for item in items),
            }
            for label, value in values.items():
                self.dashboard_metrics[label].value_label.setText(str(value))
        self.refresh_analytics_chart()

        self.dashboard_recent.clear()
        for item in items[:10]:
            row = QListWidgetItem(self.dashboard_recent)
            row.setText(f"{item.category}  •  {item.content[:90].replace(chr(10), ' ')}  •  {item.timestamp}")
            row.setData(Qt.UserRole, item)

        if items:
            top_category = Counter(item.category for item in items).most_common(1)[0][0]
            self.dashboard_insight.setText(
                f"{top_category} is your most common clip category. "
                f"You have {sum(item.pinned for item in items)} pinned items."
            )
        else:
            self.dashboard_insight.setText("Copy text or an image to begin generating insights.")

        for index in range(self.pages.count()):
            page = self.pages.widget(index)
            if hasattr(page, "grid"):
                self.refresh_clip_page(page)

    def copy_item(self, item):
        if not item:
            return
        if item.data_type == "image" and item.image_path and os.path.exists(item.image_path):
            pixmap = QPixmap(item.image_path)
            QApplication.clipboard().setPixmap(pixmap)
        else:
            QApplication.clipboard().setText(item.content)
            self.last_clipboard = item.content
        self.statusBar().showMessage("Copied to clipboard")

    def toggle_pin(self, item):
        if not item:
            return
        item.pinned = not item.pinned
        self.repository.update(item)
        self.statusBar().showMessage("Favorite updated")
        self.refresh_all()

    def delete_item(self, item):
        if not item:
            return
        reply = QMessageBox.question(
            self,
            "Delete clip",
            "Delete this clipboard item?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.repository.delete(item.id)
            self.selected_item = None
            self.statusBar().showMessage("Clip deleted")
            self.refresh_all()

    def clear_history(self):
        reply = QMessageBox.question(
            self,
            "Clear history",
            "Delete all clipboard history, including favorites?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.repository.clear()
            self.selected_item = None
            self.statusBar().showMessage("Clipboard history cleared")
            self.refresh_all()

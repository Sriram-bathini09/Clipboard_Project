from dataclasses import dataclass


@dataclass(frozen=True)
class Elevation:
    blur: int
    y: int
    color: str
    top_border: str


DARK_COLORS = {
    "canvas": "#111318",
    "background": "#111318",
    "sidebar": "#181B23",
    "surface_elevated": "#242936",
    "surface_overlay": "#2D3444",
    "content": "#1C2029",
    "card": "#242936",
    "hover": "#2D3444",
    "border_subtle": "#303644",
    "border": "#303644",
    "border_focus": "#8175F5",
    "accent": "#8175F5",
    "accent_hover": "#9388FF",
    "secondary_accent": "#5595F5",
    "success": "#2DBD85",
    "danger": "#E65B65",
    "text_primary": "#F5F6FA",
    "text": "#F5F6FA",
    "text_secondary": "#A0A6B5",
    "muted": "#A0A6B5",
    "navbar": "#181B23",
    "navbar_border": "#303644",
    "button_primary": "#8175F5",
    "button_primary_hover": "#9388FF",
    "button_primary_pressed": "#7166DF",
    "button_primary_text": "#FFFFFF",
    "button_secondary": "#303747",
    "button_secondary_hover": "#3B4558",
    "button_secondary_pressed": "#454F63",
    "button_secondary_text": "#F5F6FA",
    "button_ghost_hover": "#303747",
    "button_ghost_pressed": "#3B4558",
    "button_icon_text": "#D9DCEC",
    "button_danger": "#E65B65",
    "button_danger_hover": "#F16C76",
    "button_danger_text": "#FFFFFF",
    "button_active": "#353F66",
    "button_active_text": "#C9CFFF",
}


LIGHT_COLORS = {
    "canvas": "#F5F6FA",
    "background": "#F5F6FA",
    "sidebar": "#FFFFFF",
    "surface_elevated": "#FFFFFF",
    "surface_overlay": "#F8F9FC",
    "content": "#F8F9FC",
    "card": "#FFFFFF",
    "hover": "#F0F1F8",
    "border_subtle": "#DDE1EA",
    "border": "#DDE1EA",
    "border_focus": "#7057E8",
    "accent": "#7057E8",
    "accent_hover": "#806AF0",
    "secondary_accent": "#397BEA",
    "success": "#248C69",
    "danger": "#D94C57",
    "text_primary": "#202330",
    "text": "#202330",
    "text_secondary": "#747B8C",
    "muted": "#747B8C",
    "navbar": "#FFFFFF",
    "navbar_border": "#DDE1EA",
    "button_primary": "#5B47C7",
    "button_primary_hover": "#4F3DB8",
    "button_primary_pressed": "#4333A5",
    "button_primary_text": "#FFFFFF",
    "button_secondary": "#E9EDF5",
    "button_secondary_hover": "#DDE3EE",
    "button_secondary_pressed": "#CFD7E6",
    "button_secondary_text": "#202330",
    "button_ghost_hover": "#E8ECF4",
    "button_ghost_pressed": "#DDE3EE",
    "button_icon_text": "#4B5568",
    "button_danger": "#C43C49",
    "button_danger_hover": "#AE303C",
    "button_danger_text": "#FFFFFF",
    "button_active": "#DDE6FF",
    "button_active_text": "#4F3DB8",
}


DARK_SHADOWS = {
    "card": Elevation(24, 7, "#00000055", "#FFFFFF12"),
    "sidebar": Elevation(26, 5, "#00000066", "#FFFFFF08"),
    "popover": Elevation(32, 10, "#00000070", "#FFFFFF16"),
}


LIGHT_SHADOWS = {
    "card": Elevation(20, 6, "#0F172A14", "#FFFFFF"),
    "sidebar": Elevation(18, 4, "#0F172A12", "#FFFFFF"),
    "popover": Elevation(26, 9, "#0F172A1F", "#FFFFFF"),
}


class ThemeManager:
    def __init__(self, theme_name="Dark"):
        self.theme_name = theme_name if theme_name in ("Dark", "Light", "System") else "Dark"

    @property
    def colors(self):
        if self.theme_name == "Light":
            return LIGHT_COLORS
        if self.theme_name == "System":
            try:
                from PySide6.QtGui import QGuiApplication
                color_scheme = str(QGuiApplication.styleHints().colorScheme())
                if "Light" in color_scheme:
                    return LIGHT_COLORS
            except (ImportError, AttributeError):
                pass
        return DARK_COLORS

    @property
    def palette(self):
        return self.colors

    @property
    def shadows(self):
        return LIGHT_SHADOWS if not self.is_dark() else DARK_SHADOWS

    def is_dark(self):
        if self.theme_name == "System":
            try:
                from PySide6.QtGui import QGuiApplication
                from PySide6.QtCore import Qt
                scheme = QGuiApplication.styleHints().colorScheme()
                return scheme == Qt.ColorScheme.Dark
            except (ImportError, AttributeError):
                return True
        return self.theme_name == "Dark"

    def elevation(self, name="card"):
        return self.shadows.get(name, self.shadows["card"])

    def qcolor(self, hex_color):
        try:
            from PySide6.QtGui import QColor
            color = hex_color
            if len(color) == 9:
                return QColor(color)
            return QColor(color)
        except ImportError:
            return hex_color

    def set_theme(self, theme_name):
        if theme_name not in ("Dark", "Light", "System"):
            raise ValueError("Theme must be 'Dark', 'Light', or 'System'")
        self.theme_name = theme_name
        return self.stylesheet()

    def stylesheet(self):
        colors = self.colors
        if not self.is_dark():
            normal_button = colors["button_secondary"]
            normal_button_hover = colors["button_secondary_hover"]
            normal_button_pressed = colors["button_secondary_pressed"]
            normal_button_text = colors["button_secondary_text"]
            primary_button_hover = colors["button_primary_hover"]
            primary_button_pressed = colors["button_primary_pressed"]
        else:
            normal_button = colors["button_secondary"]
            normal_button_hover = colors["button_secondary_hover"]
            normal_button_pressed = colors["button_secondary_pressed"]
            normal_button_text = colors["button_secondary_text"]
            primary_button_hover = colors["button_primary_hover"]
            primary_button_pressed = colors["button_primary_pressed"]
        return f"""
QMainWindow, QWidget {{
    background: {colors["background"]};
    color: {colors["text"]};
    font-family: "Inter", "Segoe UI";
}}
QFrame#Sidebar {{
    background: {colors["sidebar"]};
    border-right: 1px solid {colors["border"]};
}}
QFrame#Navbar {{
    background: {colors["navbar"]};
    border-bottom: 1px solid {colors["navbar_border"]};
}}
QLabel#NavbarTitle {{
    color: {colors["text_primary"]};
    font-size: 13px;
    font-weight: 700;
}}
QFrame#Card, QFrame#SettingsCard {{
    background: {colors["card"]};
    border: 1px solid {colors["border"]};
    border-radius: 8px;
}}
QFrame#CommandSearch {{
    background: {colors["surface_overlay"]};
    border: 1px solid {colors["border"]};
    border-radius: 8px;
}}
QFrame#CommandSearch:focus-within {{
    border: 1px solid {colors["border_focus"]};
}}
QLineEdit#CommandSearchInput {{
    background: transparent;
    border: none;
    padding: 4px 0;
}}
QLabel#ShortcutHint {{
    color: {colors["muted"]};
    background: {colors["card"]};
    border: 1px solid {colors["border"]};
    border-radius: 4px;
    padding: 2px 6px;
    font-size: 10px;
}}
QFrame#Preview {{
    background: {colors["sidebar"]};
    border-left: 1px solid {colors["border"]};
}}
QLabel#PageTitle, QLabel#SectionTitle {{
    color: {colors["text"]};
    font-weight: 700;
}}
QLabel#PageTitle {{ font-size: 20px; }}
QLabel#SectionTitle {{ font-size: 14px; }}
QLabel#PageSubtitle, QLabel#Subtitle, QLabel#MetricValue {{
    color: {colors["muted"]};
}}
QLabel#MetricValue {{
    color: {colors["text"]};
    font-size: 20px;
}}
QLineEdit, QComboBox, QTextEdit {{
    background: {colors["card"]};
    border: 1px solid {colors["border"]};
    border-radius: 6px;
    padding: 8px 12px;
    color: {colors["text"]};
    selection-background-color: {colors["accent"]};
}}
QLineEdit:focus, QTextEdit:focus {{
    border: 1px solid {colors["accent"]};
}}
QComboBox::drop-down {{ border: 0; width: 28px; }}
QComboBox QAbstractItemView {{
    background: {colors["card"]};
    color: {colors["text"]};
    selection-background-color: {colors["hover"]};
}}
QPushButton {{
    background: {colors["button_secondary"]};
    color: {colors["button_secondary_text"]};
    border: 1px solid {colors["border"]};
    border-radius: 6px;
    padding: 8px 12px;
    font-weight: 600;
}}
QPushButton:hover {{ background: {colors["button_secondary_hover"]}; }}
QPushButton:pressed {{ background: {colors["button_secondary_pressed"]}; }}
QPushButton:focus {{
    border: 2px solid {colors["border_focus"]};
    padding: 7px 11px;
}}
QPushButton:checked {{
    background: {colors["button_active"]};
    color: {colors["button_active_text"]};
    border: 1px solid {colors["border_focus"]};
}}
QPushButton:disabled {{
    background: {colors["surface_overlay"]};
    color: {colors["muted"]};
    border: 1px solid {colors["border"]};
}}
QPushButton#Primary {{
    background: {colors["button_primary"]};
    color: {colors["button_primary_text"]};
    border: 1px solid {colors["button_primary"]};
}}
QPushButton#Primary:hover {{ background: {colors["button_primary_hover"]}; border: 1px solid {colors["button_primary_hover"]}; }}
QPushButton#Primary:pressed {{ background: {colors["button_primary_pressed"]}; border: 1px solid {colors["button_primary_pressed"]}; }}
QPushButton#Primary:checked {{
    background: {colors["button_primary_hover"]};
    color: {colors["button_primary_text"]};
    border: 1px solid {colors["button_primary_hover"]};
}}
QPushButton#Primary:disabled {{
    background: {colors["surface_overlay"]};
    color: {colors["muted"]};
    border: 1px solid {colors["border"]};
}}
QPushButton#Secondary {{
    background: {colors["button_secondary"]};
    color: {colors["button_secondary_text"]};
    border: 1px solid {colors["border"]};
}}
QPushButton#Secondary:hover {{ background: {colors["button_secondary_hover"]}; }}
QPushButton#Secondary:pressed {{ background: {colors["button_secondary_pressed"]}; }}
QPushButton#Secondary:focus {{ border: 2px solid {colors["border_focus"]}; padding: 7px 11px; }}
QPushButton#Secondary:checked {{
    background: {colors["button_active"]};
    color: {colors["button_active_text"]};
    border: 1px solid {colors["border_focus"]};
}}
QPushButton#Secondary:disabled {{
    background: {colors["surface_overlay"]};
    color: {colors["muted"]};
    border: 1px solid {colors["border"]};
}}
QPushButton#Danger {{
    background: {colors["button_danger"]};
    color: {colors["button_danger_text"]};
    border: 1px solid {colors["button_danger"]};
}}
QPushButton#Danger:hover {{ background: {colors["button_danger_hover"]}; border: 1px solid {colors["button_danger_hover"]}; }}
QPushButton#Danger:pressed {{ background: {colors["button_danger"]}; border: 1px solid {colors["button_danger_text"]}; }}
QPushButton#Danger:disabled {{ background: {colors["surface_overlay"]}; color: {colors["muted"]}; border: 1px solid {colors["border"]}; }}
QPushButton#IconButton {{
    background: transparent;
    color: {colors["button_icon_text"]};
    border: 1px solid transparent;
}}
QPushButton#IconButton:hover {{ background: {colors["button_ghost_hover"]}; border: 1px solid {colors["border"]}; }}
QPushButton#IconButton:pressed {{ background: {colors["button_ghost_pressed"]}; border: 1px solid {colors["border"]}; }}
QPushButton#IconButton:checked {{
    background: {colors["button_active"]};
    color: {colors["button_active_text"]};
    border: 1px solid {colors["border_focus"]};
}}
QPushButton#IconButton:disabled {{ background: transparent; color: {colors["muted"]}; border: 1px solid transparent; }}
QPushButton#Active {{
    background: {colors["button_active"]};
    color: {colors["button_active_text"]};
    border: 1px solid {colors["border_focus"]};
}}
QPushButton#Active:hover {{
    background: {colors["button_secondary_hover"]};
    color: {colors["button_active_text"]};
    border: 1px solid {colors["border_focus"]};
}}
QPushButton#Active:pressed {{ background: {colors["button_secondary_pressed"]}; }}
QToolButton {{
    background: transparent;
    color: {colors["button_icon_text"]};
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 6px;
}}
QToolButton:hover {{ background: {colors["button_ghost_hover"]}; border: 1px solid {colors["border"]}; }}
QToolButton:pressed {{ background: {colors["button_ghost_pressed"]}; }}
QToolButton:checked {{ background: {colors["button_active"]}; color: {colors["button_active_text"]}; border: 1px solid {colors["border_focus"]}; }}
QToolButton:disabled {{ color: {colors["muted"]}; background: transparent; border: 1px solid transparent; }}
}}
QPushButton#Nav {{
    background: {colors["sidebar"]};
    color: {colors["muted"]};
    text-align: left;
    padding: 8px 10px;
    border-radius: 6px;
}}
QPushButton#Nav:hover {{
    background: {colors["hover"]};
    color: {colors["text"]};
}}
QPushButton#Nav:checked {{
    background: {colors["hover"]};
    color: {colors["text"]};
}}
QScrollArea {{
    background: transparent;
    border: none;
}}
QCheckBox {{
    spacing: 8px;
    color: {colors["text"]};
}}
QStatusBar {{
    background: {colors["sidebar"]};
    color: {colors["success"]};
    border-top: 1px solid {colors["border"]};
}}
"""

COLORS = DARK_COLORS
APP_STYLE = ThemeManager("Dark").stylesheet()

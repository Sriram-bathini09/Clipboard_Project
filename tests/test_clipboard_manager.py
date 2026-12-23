import os
from clipboard.content_detector import ClipboardItem, detect_category
from database.database_manager import DatabaseManager
from settings.theme_manager import ThemeManager


def test_category_detection():
    assert detect_category("https://example.com") == "URL"
    assert detect_category("person@example.com") == "Email"
    assert detect_category("def hello():") == "Code"


def test_repository_persistence_and_favorites(tmp_path):
    database = os.path.join(str(tmp_path), "test.db")
    repository = DatabaseManager(database)
    item = ClipboardItem("Saved text", pinned=True)
    repository.add(item)

    loaded = repository.get_all()
    assert len(loaded) == 1
    assert loaded[0].content == "Saved text"
    assert loaded[0].pinned is True

    loaded[0].pinned = False
    repository.update(loaded[0])
    assert repository.search(favorites_only=True) == []


def test_theme_manager_switches_palettes():
    theme = ThemeManager("Dark")
    assert theme.is_dark()
    assert "#111318" in theme.stylesheet()
    assert "#303747" in theme.stylesheet()
    assert "#8175F5" in theme.stylesheet()
    assert "#9388FF" in theme.stylesheet()
    assert "#454F63" in theme.stylesheet()
    assert "QPushButton:focus" in theme.stylesheet()
    assert "QPushButton:checked" in theme.stylesheet()
    assert "QPushButton#Primary" in theme.stylesheet()
    assert "QPushButton#Secondary" in theme.stylesheet()

    theme.set_theme("Light")
    assert not theme.is_dark()
    assert "#F5F6FA" in theme.stylesheet()
    assert "#E9EDF5" in theme.stylesheet()
    assert "#5B47C7" in theme.stylesheet()
    assert "#4F3DB8" in theme.stylesheet()
    assert "#CFD7E6" in theme.stylesheet()
    assert "QPushButton#Primary" in theme.stylesheet()
    assert "QPushButton#Secondary" in theme.stylesheet()
    assert "QPushButton#IconButton" in theme.stylesheet()
    assert "QPushButton#Danger" in theme.stylesheet()

    light_palette = theme.palette
    assert light_palette["button_primary"] == "#5B47C7"
    assert light_palette["button_primary_text"] == "#FFFFFF"
    assert light_palette["button_secondary"] == "#E9EDF5"
    assert light_palette["button_secondary_text"] == "#202330"
    assert light_palette["button_icon_text"] == "#4B5568"
    assert light_palette["navbar"] == "#FFFFFF"
    assert light_palette["navbar_border"] == "#DDE1EA"
    assert "background: transparent" in theme.stylesheet()


def test_app_logo_asset_exists():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    logo_path = os.path.join(project_root, "assets", "logo.png")
    assert os.path.isfile(logo_path)


def test_repository_supports_images_favorites_and_clear(tmp_path):
    database = os.path.join(str(tmp_path), "images.db")
    repository = DatabaseManager(database)
    image = ClipboardItem(
        "1280 x 720 image",
        data_type="image",
        image_path="image.png",
        pinned=True,
    )
    repository.add(image)

    assert repository.search(category="Image")[0].data_type == "image"
    assert len(repository.search(favorites_only=True)) == 1

    repository.clear()
    assert repository.get_all() == []

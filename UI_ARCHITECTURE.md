# UI Architecture

- `main.py` remains the application entry point and constructs `application.main_window.MainWindow`.
- `application/main_window.py` owns desktop-window composition, navigation, clipboard actions, AI and settings pages, and keyboard shortcuts. Existing SQLite, clipboard-monitoring, migration, and backup behavior remains unchanged.
- `application/ui_components.py` contains reusable Qt widgets: elevated frames, icon buttons, command search, and the `QGraphicsDropShadowEffect` elevation factory.
- `settings/theme_manager.py` centralizes semantic light/dark palettes and elevation definitions. QSS handles native widget states and focus rings; `ui_components.apply_elevation` handles shadows because Qt stylesheets do not provide CSS `box-shadow`.
- `clipboard/content_detector.py` and `database/database_manager.py` remain the detection and persistence boundaries.
- `storage/` remains the source of SQLite data, settings, image cache, and backup assets. Legacy files under `archive/` are not modified or deleted.
- Existing SVG assets are shared from `assets/icons/`; copy, pin, trash, sun, and moon variants use the same 24px two-stroke icon style.

## Theme switching

`MainWindow.apply_theme` updates the QSS palette, repolishes all widgets, and reapplies elevation effects to cards and the sidebar. System theme resolution selects the effective light or dark palette and shadow set.

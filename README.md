# Smart Clipboard Manager

Smart Clipboard Manager is a local-first PySide6 desktop application for capturing,
categorizing, searching, pinning, and managing text and image clipboard history.

## Architecture

```text
smart_clipboard_manager/
├── main.py
├── application/         # Main window and desktop application shell
├── clipboard/           # Clipboard item model and content classification
├── database/            # SQLite persistence and migrations
├── settings/            # Theme and application setting resources
├── assets/icons/        # Lucide-style SVG icons
├── storage/
│   ├── application_data/ # SQLite database and settings
│   ├── clipboard_images/ # Stored clipboard image files
│   └── backups/          # Historical data and legacy archives
├── tests/               # Automated tests
└── archive/legacy_tkinter/
```

## Technology

- Python
- PySide6
- SQLite
- Pillow
- Pyperclip
- Keyring
- Pytest

## Installation

```powershell
py -m pip install -r requirements.txt
```

## Run

```powershell
py main.py
```

## Features

- Automatic clipboard monitoring
- Text and image history
- Smart content categories
- Search and favorites
- Copy, pin, and delete actions
- SQLite persistence
- Legacy JSON migration
- Secure keyring storage for AI API keys

## AI configuration

Configure the API endpoint, model, and API key in the application settings page.
API keys are stored through the system keyring. The key is not written to JSON.
Clipboard content is sent only after explicit confirmation.

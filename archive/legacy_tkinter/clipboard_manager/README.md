# 📋 Smart Clipboard Manager

A beautiful desktop app that tracks your clipboard history, auto-categorizes content,
and lets you search, pin, and manage everything you've ever copied.

---

## ✨ Features

| Feature | Details |
|---|---|
| 🔄 **Auto-Monitor** | Watches clipboard every 0.8s in background |
| 🏷️ **Auto-Categorize** | URL, Email, Phone, Code, Number, Text, Short Text |
| 🔍 **Search** | Real-time fuzzy search across all history |
| 📌 **Pin Items** | Keep important items at the top |
| 👀 **Preview Panel** | Full content view with char/word/line count |
| 💾 **Persistent** | History saved to `clipboard_data.json` |
| 📋 **One-click Copy** | Double-click any item to copy it back |
| 🗑️ **Delete / Clear All** | Remove individual items or wipe everything |
| 🎨 **Dark UI** | Sleek dark theme with color-coded categories |

---

## 🚀 Setup & Run (VS Code)

### Step 1 — Open the folder in VS Code
```
File → Open Folder → select the `clipboard_manager` folder
```

### Step 2 — Open a Terminal in VS Code
```
Terminal → New Terminal   (or  Ctrl + ` )
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Run the app
```bash
python clipboard_manager.py
```

---

## 🖥️ Usage Guide

| Action | How |
|---|---|
| Copy anything | Just copy normally — it appears automatically |
| Select an item | Click once to preview in the right panel |
| Copy back | Double-click a card OR use the Copy button |
| Pin/Unpin | Click 📌 Pin in the detail panel |
| Search | Type in the search box (live filter) |
| Filter by type | Use the dropdown (URL, Code, Email…) |
| Delete one | Select → 🗑 Delete |
| Clear all | "Clear All" button (top right) |

---

## 📁 File Structure

```
clipboard_manager/
├── clipboard_manager.py   ← Main application
├── requirements.txt       ← Dependencies
├── README.md              ← This file
└── clipboard_data.json    ← Auto-created on first run
```

---

## 🐍 Requirements

- Python 3.8+
- `pyperclip` — clipboard access
- `Pillow` — image support
- `tkinter` — built into Python (no install needed)

---

## ⚠️ Notes

- On **Linux**, you may need `xclip` or `xsel`:
  ```bash
  sudo apt install xclip
  ```
- On **macOS**, clipboard access works out of the box.
- On **Windows**, everything works natively.

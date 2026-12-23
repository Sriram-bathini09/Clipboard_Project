import tkinter as tk
from tkinter import ttk, messagebox
import pyperclip
import threading
import time
import json
import os
import re
from datetime import datetime
from PIL import Image, ImageTk
import io
import hashlib

# ─────────────────────────────────────────────
#  DATA FILE
# ─────────────────────────────────────────────
DATA_FILE = "clipboard_data.json"

# ─────────────────────────────────────────────
#  CATEGORY DETECTION
# ─────────────────────────────────────────────
def detect_category(text):
    if not text or not isinstance(text, str):
        return "Other"
    text_stripped = text.strip()

    url_pattern = re.compile(
        r'^(https?://|ftp://|www\.)\S+', re.IGNORECASE)
    if url_pattern.match(text_stripped):
        return "URL"

    email_pattern = re.compile(r'^[\w\.\+\-]+@[\w\-]+\.[a-zA-Z]{2,}$')
    if email_pattern.match(text_stripped):
        return "Email"

    phone_pattern = re.compile(r'^[\+\d][\d\s\-\(\)]{6,}$')
    if phone_pattern.match(text_stripped):
        return "Phone"

    code_keywords = [
        r'\bdef \w+\(', r'\bclass \w+', r'\bimport \w+', r'\bfrom \w+ import',
        r'\bfunction\s*\w*\s*\(', r'\bconst \w+\s*=', r'\blet \w+\s*=', r'\bvar \w+\s*=',
        r'#include\s*[<"]', r'\bpublic\s+static\s+void\b',
        r'\bif\s*\(.+\)\s*\{', r'\bfor\s*\(.+\)\s*\{',
        r'^\s*(>>>|\.\.\.)\s',
        r'<[a-zA-Z][^>]*>.*</[a-zA-Z]+>',
        r'\$\w+\s*=', r'\becho\b', r'\bSELECT\b.*\bFROM\b',
    ]
    for pattern in code_keywords:
        if re.search(pattern, text_stripped, re.IGNORECASE | re.MULTILINE):
            return "Code"

    number_pattern = re.compile(r'^-?\d+(\.\d+)?$')
    if number_pattern.match(text_stripped):
        return "Number"

    if len(text_stripped) < 60 and '\n' not in text_stripped:
        return "Short Text"

    return "Text"


CATEGORY_ICONS = {
    "URL":        "🔗",
    "Email":      "📧",
    "Phone":      "📞",
    "Code":       "💻",
    "Number":     "🔢",
    "Short Text": "✏️",
    "Text":       "📄",
    "Image":      "🖼️",
    "Other":      "📋",
}

CATEGORY_COLORS = {
    "URL":        "#4FC3F7",
    "Email":      "#81C784",
    "Phone":      "#FFB74D",
    "Code":       "#CE93D8",
    "Number":     "#F48FB1",
    "Short Text": "#80DEEA",
    "Text":       "#A5D6A7",
    "Image":      "#FFCC80",
    "Other":      "#B0BEC5",
}

# ─────────────────────────────────────────────
#  CLIPBOARD ITEM
# ─────────────────────────────────────────────
class ClipboardItem:
    def __init__(self, content, category=None, timestamp=None, pinned=False, item_id=None):
        self.content   = content
        self.category  = category or detect_category(content)
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.pinned    = pinned
        self.id        = item_id or hashlib.md5((content + self.timestamp).encode()).hexdigest()[:8]

    def to_dict(self):
        return {
            "id":        self.id,
            "content":   self.content,
            "category":  self.category,
            "timestamp": self.timestamp,
            "pinned":    self.pinned,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            content=d["content"],
            category=d["category"],
            timestamp=d["timestamp"],
            pinned=d.get("pinned", False),
            item_id=d.get("id"),
        )

# ─────────────────────────────────────────────
#  STORAGE
# ─────────────────────────────────────────────
def load_history():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return [ClipboardItem.from_dict(d) for d in data]
        except Exception:
            return []
    return []

def save_history(items):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([i.to_dict() for i in items], f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Save error: {e}")

# ─────────────────────────────────────────────
#  MAIN APPLICATION
# ─────────────────────────────────────────────
class ClipboardManager:
    def __init__(self, root):
        self.root = root
        self.root.title("📋 Smart Clipboard Manager")
        self.root.geometry("960x680")
        self.root.minsize(760, 520)
        self.root.configure(bg="#0F1117")

        self.history         = load_history()
        self.filtered        = []
        self.last_clipboard  = ""
        self.monitoring      = True
        self.search_var      = tk.StringVar()
        self.filter_category = tk.StringVar(value="All")
        self.selected_item   = None

        self._apply_style()
        self._build_ui()
        self._refresh_list()
        self._start_monitor()

    # ── STYLE ─────────────────────────────────
    def _apply_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TFrame",       background="#0F1117")
        style.configure("Card.TFrame",  background="#1A1D27")
        style.configure("TLabel",       background="#0F1117",  foreground="#E0E0E0", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#0F1117",  foreground="#FFFFFF", font=("Segoe UI", 18, "bold"))
        style.configure("Sub.TLabel",   background="#0F1117",  foreground="#888",    font=("Segoe UI", 9))
        style.configure("Cat.TLabel",   background="#1A1D27",  foreground="#E0E0E0", font=("Segoe UI", 9))
        style.configure("Count.TLabel", background="#0F1117",  foreground="#6C63FF", font=("Segoe UI", 10, "bold"))

        style.configure("TButton",
            background="#6C63FF", foreground="white",
            font=("Segoe UI", 9, "bold"), borderwidth=0, relief="flat", padding=(10, 6))
        style.map("TButton",
            background=[("active", "#574FD6"), ("pressed", "#4A43B8")])

        style.configure("Danger.TButton",
            background="#E53935", foreground="white",
            font=("Segoe UI", 9, "bold"), borderwidth=0, relief="flat", padding=(10, 6))
        style.map("Danger.TButton",
            background=[("active", "#C62828")])

        style.configure("Pin.TButton",
            background="#FFB300", foreground="#1A1D27",
            font=("Segoe UI", 9, "bold"), borderwidth=0, relief="flat", padding=(10, 6))
        style.map("Pin.TButton",
            background=[("active", "#FF8F00")])

        style.configure("TEntry",
            fieldbackground="#1A1D27", foreground="#E0E0E0",
            insertcolor="#6C63FF", borderwidth=0, relief="flat",
            font=("Segoe UI", 11), padding=8)

        style.configure("TCombobox",
            fieldbackground="#1A1D27", foreground="#E0E0E0",
            background="#1A1D27", selectbackground="#6C63FF",
            font=("Segoe UI", 10))

        style.configure("Vertical.TScrollbar",
            background="#1A1D27", troughcolor="#0F1117",
            arrowcolor="#6C63FF", borderwidth=0)

    # ── UI BUILD ──────────────────────────────
    def _build_ui(self):
        # ── Header ──
        header = ttk.Frame(self.root, style="TFrame", padding=(20, 16, 20, 8))
        header.pack(fill="x")

        ttk.Label(header, text="📋 Smart Clipboard Manager", style="Title.TLabel").pack(side="left")

        self.status_lbl = ttk.Label(header, text="● Monitoring", style="Sub.TLabel",
                                    foreground="#4CAF50")
        self.status_lbl.pack(side="right", padx=8)

        self.count_lbl = ttk.Label(header, text="0 items", style="Count.TLabel")
        self.count_lbl.pack(side="right", padx=16)

        # ── Search & Filter bar ──
        bar = ttk.Frame(self.root, style="TFrame", padding=(20, 4, 20, 8))
        bar.pack(fill="x")

        search_frame = tk.Frame(bar, bg="#1A1D27", padx=4, pady=2)
        search_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        tk.Label(search_frame, text="🔍", bg="#1A1D27", fg="#888",
                 font=("Segoe UI", 12)).pack(side="left", padx=(4, 0))
        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var,
                                     bg="#1A1D27", fg="#E0E0E0", insertbackground="#6C63FF",
                                     relief="flat", font=("Segoe UI", 11), bd=0)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=6, pady=6)
        self.search_entry.bind("<KeyRelease>", lambda e: self._refresh_list())

        categories = ["All"] + list(CATEGORY_ICONS.keys())
        self.cat_combo = ttk.Combobox(bar, textvariable=self.filter_category,
                                       values=categories, state="readonly",
                                       width=14, font=("Segoe UI", 10))
        self.cat_combo.pack(side="left", padx=(0, 10))
        self.cat_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_list())

        ttk.Button(bar, text="Clear All", style="Danger.TButton",
                   command=self._clear_all).pack(side="right")

        # ── Separator ──
        sep = tk.Frame(self.root, bg="#2A2D3A", height=1)
        sep.pack(fill="x", padx=20)

        # ── Main pane ──
        pane = tk.PanedWindow(self.root, orient="horizontal",
                               bg="#0F1117", sashwidth=4, sashrelief="flat")
        pane.pack(fill="both", expand=True, padx=20, pady=12)

        # Left: list
        left = tk.Frame(pane, bg="#0F1117")
        pane.add(left, minsize=320)

        list_frame = tk.Frame(left, bg="#1A1D27", bd=0)
        list_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(list_frame, bg="#1A1D27", highlightthickness=0)
        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.list_inner = tk.Frame(self.canvas, bg="#1A1D27")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.list_inner, anchor="nw")

        self.list_inner.bind("<Configure>", self._on_list_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Right: detail panel
        right = tk.Frame(pane, bg="#0F1117")
        pane.add(right, minsize=280)

        self.detail_frame = tk.Frame(right, bg="#1A1D27", bd=0)
        self.detail_frame.pack(fill="both", expand=True)
        self._build_detail_empty()

    def _on_list_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ── DETAIL PANEL ──────────────────────────
    def _build_detail_empty(self):
        for w in self.detail_frame.winfo_children():
            w.destroy()
        tk.Label(self.detail_frame, text="👆\n\nSelect an item\nto preview",
                 bg="#1A1D27", fg="#555", font=("Segoe UI", 12),
                 justify="center").pack(expand=True)

    def _build_detail(self, item):
        for w in self.detail_frame.winfo_children():
            w.destroy()

        # Top section
        top = tk.Frame(self.detail_frame, bg="#1A1D27", padx=16, pady=14)
        top.pack(fill="x")

        icon  = CATEGORY_ICONS.get(item.category, "📋")
        color = CATEGORY_COLORS.get(item.category, "#B0BEC5")
        tk.Label(top, text=f"{icon} {item.category}", bg=color,
                 fg="#0F1117", font=("Segoe UI", 9, "bold"),
                 padx=8, pady=3).pack(anchor="w")

        tk.Label(top, text=item.timestamp, bg="#1A1D27",
                 fg="#888", font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))

        if item.pinned:
            tk.Label(top, text="📌 Pinned", bg="#1A1D27",
                     fg="#FFB300", font=("Segoe UI", 8, "bold")).pack(anchor="w")

        sep = tk.Frame(self.detail_frame, bg="#2A2D3A", height=1)
        sep.pack(fill="x", padx=16)

        # Content preview
        preview_frame = tk.Frame(self.detail_frame, bg="#1A1D27", padx=16, pady=10)
        preview_frame.pack(fill="both", expand=True)

        tk.Label(preview_frame, text="CONTENT", bg="#1A1D27",
                 fg="#555", font=("Segoe UI", 8, "bold")).pack(anchor="w")

        text_box = tk.Text(preview_frame, bg="#0F1117", fg="#E0E0E0",
                           font=("Consolas", 10) if item.category == "Code" else ("Segoe UI", 10),
                           relief="flat", wrap="word", bd=0, padx=8, pady=8,
                           selectbackground="#6C63FF")
        text_box.pack(fill="both", expand=True, pady=(4, 0))
        text_box.insert("1.0", item.content)
        text_box.config(state="disabled")

        # Stats
        stats = tk.Frame(self.detail_frame, bg="#242736", padx=16, pady=8)
        stats.pack(fill="x")
        chars = len(item.content)
        words = len(item.content.split())
        lines = item.content.count('\n') + 1
        tk.Label(stats, text=f"{chars} chars  •  {words} words  •  {lines} lines",
                 bg="#242736", fg="#888", font=("Segoe UI", 8)).pack(anchor="w")

        # Action buttons
        btns = tk.Frame(self.detail_frame, bg="#1A1D27", padx=16, pady=12)
        btns.pack(fill="x")

        ttk.Button(btns, text="📋 Copy",
                   command=lambda: self._copy_item(item)).pack(side="left", padx=(0, 6))
        pin_text = "📌 Unpin" if item.pinned else "📌 Pin"
        ttk.Button(btns, text=pin_text, style="Pin.TButton",
                   command=lambda: self._toggle_pin(item)).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="🗑 Delete", style="Danger.TButton",
                   command=lambda: self._delete_item(item)).pack(side="left")

    # ── LIST RENDERING ────────────────────────
    def _refresh_list(self):
        query    = self.search_var.get().lower()
        cat_filt = self.filter_category.get()

        items = list(self.history)
        # filter
        if cat_filt != "All":
            items = [i for i in items if i.category == cat_filt]
        if query:
            items = [i for i in items if query in i.content.lower()]

        # pinned first
        items = sorted(items, key=lambda i: (not i.pinned, i.timestamp), reverse=True)
        items = sorted(items, key=lambda i: not i.pinned)
        self.filtered = items

        # clear old cards
        for w in self.list_inner.winfo_children():
            w.destroy()

        if not items:
            tk.Label(self.list_inner, text="No items found",
                     bg="#1A1D27", fg="#555",
                     font=("Segoe UI", 11)).pack(expand=True, pady=40)
        else:
            for item in items:
                self._build_card(item)

        self.count_lbl.config(text=f"{len(items)} item{'s' if len(items)!=1 else ''}")

    def _build_card(self, item):
        color = CATEGORY_COLORS.get(item.category, "#B0BEC5")
        icon  = CATEGORY_ICONS.get(item.category, "📋")

        card = tk.Frame(self.list_inner, bg="#1A1D27", cursor="hand2")
        card.pack(fill="x", padx=6, pady=3)

        # Left accent bar
        bar = tk.Frame(card, bg=color, width=4)
        bar.pack(side="left", fill="y")

        inner = tk.Frame(card, bg="#1A1D27", padx=10, pady=8)
        inner.pack(side="left", fill="x", expand=True)

        # Top row
        top_row = tk.Frame(inner, bg="#1A1D27")
        top_row.pack(fill="x")

        tk.Label(top_row, text=f"{icon} {item.category}", bg=color,
                 fg="#0F1117", font=("Segoe UI", 7, "bold"),
                 padx=5, pady=1).pack(side="left")

        if item.pinned:
            tk.Label(top_row, text="📌", bg="#1A1D27",
                     fg="#FFB300", font=("Segoe UI", 9)).pack(side="left", padx=4)

        tk.Label(top_row, text=item.timestamp[-8:], bg="#1A1D27",
                 fg="#555", font=("Segoe UI", 7)).pack(side="right")

        # Preview text
        preview = item.content[:80].replace('\n', ' ') + ("…" if len(item.content) > 80 else "")
        tk.Label(inner, text=preview, bg="#1A1D27", fg="#CCCCCC",
                 font=("Segoe UI", 9), anchor="w", justify="left",
                 wraplength=280).pack(fill="x", pady=(4, 0))

        # Click binding
        def on_click(e, i=item):
            self.selected_item = i
            self._build_detail(i)
            self._highlight_card(card)

        def on_double(e, i=item):
            self._copy_item(i)

        for w in [card, bar, inner] + list(inner.winfo_children()) + list(top_row.winfo_children()):
            w.bind("<Button-1>", on_click)
            w.bind("<Double-Button-1>", on_double)

        card._item = item
        card._base_bg = "#1A1D27"

        # Hover effect
        def on_enter(e, c=card):
            self._set_card_bg(c, "#242736")
        def on_leave(e, c=card):
            selected = getattr(c, "_selected", False)
            self._set_card_bg(c, "#2D3154" if selected else "#1A1D27")

        for w in [card, bar, inner] + list(inner.winfo_children()) + list(top_row.winfo_children()):
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

    def _highlight_card(self, selected_card):
        for card in self.list_inner.winfo_children():
            if isinstance(card, tk.Frame):
                card._selected = (card is selected_card)
                bg = "#2D3154" if card._selected else "#1A1D27"
                self._set_card_bg(card, bg)

    def _set_card_bg(self, card, color):
        try:
            card.config(bg=color)
            for w in card.winfo_children():
                if isinstance(w, tk.Frame):
                    w.config(bg=color)
                    for ww in w.winfo_children():
                        if isinstance(ww, tk.Label) and ww.cget("bg") in ("#1A1D27","#242736","#2D3154"):
                            ww.config(bg=color)
        except Exception:
            pass

    # ── ACTIONS ───────────────────────────────
    def _copy_item(self, item):
        pyperclip.copy(item.content)
        self._flash_status("✅ Copied to clipboard!")

    def _toggle_pin(self, item):
        item.pinned = not item.pinned
        save_history(self.history)
        self._refresh_list()
        if self.selected_item and self.selected_item.id == item.id:
            self._build_detail(item)

    def _delete_item(self, item):
        self.history = [i for i in self.history if i.id != item.id]
        save_history(self.history)
        self.selected_item = None
        self._build_detail_empty()
        self._refresh_list()

    def _clear_all(self):
        if messagebox.askyesno("Clear All",
                               "Delete ALL clipboard history?\nPinned items will also be removed."):
            self.history = []
            save_history(self.history)
            self.selected_item = None
            self._build_detail_empty()
            self._refresh_list()

    def _flash_status(self, msg):
        self.status_lbl.config(text=msg, foreground="#4CAF50")
        self.root.after(2000, lambda: self.status_lbl.config(
            text="● Monitoring", foreground="#4CAF50"))

    # ── MONITOR ───────────────────────────────
    def _start_monitor(self):
        t = threading.Thread(target=self._monitor_loop, daemon=True)
        t.start()

    def _monitor_loop(self):
        while self.monitoring:
            try:
                current = pyperclip.paste()
                if current and current != self.last_clipboard:
                    self.last_clipboard = current
                    # avoid duplicates
                    existing = [i for i in self.history if i.content == current]
                    if not existing:
                        item = ClipboardItem(current)
                        self.history.insert(0, item)
                        # cap at 500 items
                        if len(self.history) > 500:
                            unpinned = [i for i in self.history if not i.pinned]
                            if unpinned:
                                self.history.remove(unpinned[-1])
                        save_history(self.history)
                        self.root.after(0, self._refresh_list)
            except Exception:
                pass
            time.sleep(0.8)

    def on_close(self):
        self.monitoring = False
        self.root.destroy()


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app  = ClipboardManager(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

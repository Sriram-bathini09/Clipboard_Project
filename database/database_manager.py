import json
import os
import sqlite3
from datetime import datetime

from clipboard.content_detector import ClipboardItem


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "storage", "application_data")
DATABASE_FILE = os.path.join(DATA_DIR, "clipboard_manager.db")
LEGACY_JSON_FILE = os.path.join(DATA_DIR, "clipboard_data.json")
LEGACY_MIGRATED_FILE = os.path.join(DATA_DIR, "clipboard_data.json.migrated")


class DatabaseManager:
    def __init__(self, database_file=None):
        self.database_file = database_file or DATABASE_FILE
        self.initialize()
        if database_file is None:
            self.migrate_legacy_json()

    def connection(self):
        connection = sqlite3.connect(self.database_file)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self.connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS clipboard_items (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    pinned INTEGER NOT NULL DEFAULT 0,
                    data_type TEXT NOT NULL DEFAULT 'text',
                    image_path TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            existing_columns = {
                row[1] for row in connection.execute("PRAGMA table_info(clipboard_items)").fetchall()
            }
            if "data_type" not in existing_columns:
                connection.execute(
                    "ALTER TABLE clipboard_items "
                    "ADD COLUMN data_type TEXT NOT NULL DEFAULT 'text'"
                )
            if "image_path" not in existing_columns:
                connection.execute(
                    "ALTER TABLE clipboard_items ADD COLUMN image_path TEXT"
                )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_clipboard_timestamp "
                "ON clipboard_items(timestamp DESC)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_clipboard_category "
                "ON clipboard_items(category)"
            )

    def migrate_legacy_json(self):
        legacy_file = LEGACY_JSON_FILE if os.path.exists(LEGACY_JSON_FILE) else LEGACY_MIGRATED_FILE
        if not os.path.exists(legacy_file):
            return
        try:
            with open(legacy_file, "r", encoding="utf-8") as file:
                data = json.load(file)
            items = [ClipboardItem.from_dict(entry) for entry in data]
            if items and not self.get_all():
                self.replace_all(items)
        except (OSError, json.JSONDecodeError, KeyError, TypeError):
            return

    def get_all(self):
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT id, content, category, timestamp, pinned, data_type, image_path
                FROM clipboard_items
                ORDER BY pinned DESC, timestamp DESC
                """
            ).fetchall()
        return [
            ClipboardItem(
                content=row[1],
                category=row[2],
                timestamp=row[3],
                pinned=bool(row[4]),
                item_id=row[0],
                data_type=row[5] or "text",
                image_path=row[6],
            )
            for row in rows
        ]

    def search(self, query="", category="All", favorites_only=False):
        items = self.get_all()
        query = query.strip().lower()
        if category != "All":
            items = [item for item in items if item.category == category]
        if favorites_only:
            items = [item for item in items if item.pinned]
        if query:
            items = [item for item in items if query in item.content.lower()]
        return items

    def add(self, item):
        with self.connection() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO clipboard_items
                    (id, content, category, timestamp, pinned, data_type, image_path, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.id,
                    item.content,
                    item.category,
                    item.timestamp,
                    int(item.pinned),
                    item.data_type,
                    item.image_path,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )

    def replace_all(self, items):
        with self.connection() as connection:
            connection.execute("DELETE FROM clipboard_items")
            connection.executemany(
                """
                INSERT INTO clipboard_items
                    (id, content, category, timestamp, pinned, data_type, image_path, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        item.id,
                        item.content,
                        item.category,
                        item.timestamp,
                        int(item.pinned),
                        item.data_type,
                        item.image_path,
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    )
                    for item in items
                ],
            )

    def update(self, item):
        with self.connection() as connection:
            connection.execute(
                """
                UPDATE clipboard_items
                SET content = ?, category = ?, timestamp = ?, pinned = ?, data_type = ?, image_path = ?
                WHERE id = ?
                """,
                (
                    item.content,
                    item.category,
                    item.timestamp,
                    int(item.pinned),
                    item.data_type,
                    item.image_path,
                    item.id,
                ),
            )

    def delete(self, item_id):
        with self.connection() as connection:
            connection.execute("DELETE FROM clipboard_items WHERE id = ?", (item_id,))

    def clear(self):
        with self.connection() as connection:
            connection.execute("DELETE FROM clipboard_items")

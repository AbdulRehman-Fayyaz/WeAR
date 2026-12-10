from contextlib import closing
from pathlib import Path
import sqlite3


DATABASE_PATH = Path(__file__).resolve().parent / "wardrobe.db"
DEFAULT_CATEGORIES = ("Shirt", "Pants", "Jacket", "Shoes")


def _initialize_tables(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            max_wears_before_laundry INTEGER NOT NULL DEFAULT 3
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS clothes (
            id INTEGER PRIMARY KEY,
            image_path TEXT,
            category TEXT,
            color TEXT,
            style_description TEXT,
            wear_count INTEGER NOT NULL DEFAULT 0,
            in_laundry INTEGER NOT NULL DEFAULT 0 CHECK (in_laundry IN (0, 1))
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY NOT NULL,
            value TEXT
        )
        """
    )

    if not connection.execute("SELECT 1 FROM categories LIMIT 1").fetchone():
        connection.executemany(
            "INSERT INTO categories (name) VALUES (?)",
            ((name,) for name in DEFAULT_CATEGORIES),
        )
    if not connection.execute("SELECT 1 FROM settings LIMIT 1").fetchone():
        connection.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?)",
            ("vision_model", "llava"),
        )


def initialize_database() -> None:
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            _initialize_tables(connection)


def get_vision_model() -> str | None:
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        row = connection.execute(
            "SELECT value FROM settings WHERE key = ?", ("vision_model",)
        ).fetchone()
    return row[0] if row else None


def set_vision_model(model: str) -> None:
    if not model.strip():
        raise ValueError("Vision model name cannot be empty.")
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO settings (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                ("vision_model", model),
            )
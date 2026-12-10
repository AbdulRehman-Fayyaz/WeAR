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
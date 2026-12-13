from contextlib import closing
from pathlib import Path
import sqlite3
from typing import TypedDict


DATABASE_PATH = Path(__file__).resolve().parent / "wardrobe.db"
DEFAULT_CATEGORIES = ("Shirt", "Pants", "Jacket", "Shoes")


class OutfitItem(TypedDict):
    id: int
    category: str
    color: str
    style_description: str
    image_path: str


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


def get_categories() -> list[str]:
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        rows = connection.execute("SELECT name FROM categories ORDER BY name").fetchall()
    return [row[0] for row in rows]


def get_clean_clothes_for_categories(categories: list[str]) -> list[OutfitItem]:
    if not categories:
        return []
    placeholders = ", ".join("?" for _ in categories)
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            f"""
            SELECT id, category, color, style_description, image_path
            FROM clothes
            WHERE in_laundry = 0 AND category COLLATE NOCASE IN ({placeholders})
            ORDER BY id
            """,
            categories,
        ).fetchall()
    return [
        OutfitItem(
            id=row["id"],
            category=row["category"],
            color=row["color"],
            style_description=row["style_description"],
            image_path=row["image_path"],
        )
        for row in rows
    ]


def save_clothing_item(
    image_path: str, category: str, color: str, style_description: str
) -> None:
    if not all(value.strip() for value in (image_path, category, color, style_description)):
        raise ValueError("Image path and clothing details must not be empty.")

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT name FROM categories WHERE name = ? COLLATE NOCASE",
                (category.strip(),),
            ).fetchone()
            if row:
                category = row[0]
            else:
                category = category.strip()
                connection.execute("INSERT INTO categories (name) VALUES (?)", (category,))
            connection.execute(
                """
                INSERT INTO clothes (image_path, category, color, style_description)
                VALUES (?, ?, ?, ?)
                """,
                (image_path, category, color.strip(), style_description.strip()),
            )


def get_clothing_items(filter_name: str = "All Clothes") -> list[dict[str, object]]:
    filters = {
        "All Clothes": "",
        "Clean Clothes Only": "WHERE clothes.in_laundry = 0",
        "In Laundry Basket": "WHERE clothes.in_laundry = 1",
    }
    if filter_name not in filters:
        raise ValueError(f"Unknown clothing filter: {filter_name}")

    query = f"""
        SELECT clothes.id, clothes.image_path, clothes.category, clothes.color,
               clothes.style_description, clothes.wear_count, clothes.in_laundry,
               COALESCE(categories.max_wears_before_laundry, 3)
                   AS max_wears_before_laundry
        FROM clothes
        LEFT JOIN categories
            ON categories.name = clothes.category COLLATE NOCASE
        {filters[filter_name]}
        ORDER BY clothes.category COLLATE NOCASE, clothes.id
    """
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(query).fetchall()
    return [dict(row) for row in rows]


def update_clothing_category(clothing_id: int, category: str) -> None:
    if clothing_id < 1:
        raise ValueError("Clothing item ID must be positive.")
    category = category.strip()
    if not category:
        raise ValueError("Category cannot be empty.")

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT name FROM categories WHERE name = ? COLLATE NOCASE",
                (category,),
            ).fetchone()
            if existing:
                category = existing[0]
            else:
                connection.execute(
                    "INSERT INTO categories (name) VALUES (?)", (category,)
                )
            result = connection.execute(
                "UPDATE clothes SET category = ? WHERE id = ?",
                (category, clothing_id),
            )
            if result.rowcount != 1:
                raise ValueError(f"Clothing item {clothing_id} does not exist.")


def increment_wear_count(clothing_id: int) -> None:
    if clothing_id < 1:
        raise ValueError("Clothing item ID must be positive.")
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        with connection:
            result = connection.execute(
                """
                UPDATE clothes
                SET wear_count = wear_count + 1
                WHERE id = ? AND in_laundry = 0
                """,
                (clothing_id,),
            )
            if result.rowcount != 1:
                exists = connection.execute(
                    "SELECT 1 FROM clothes WHERE id = ?", (clothing_id,)
                ).fetchone()
                if exists:
                    raise ValueError("Items in the laundry basket cannot be marked worn.")
                raise ValueError(f"Clothing item {clothing_id} does not exist.")


def set_clothing_laundry_status(
    clothing_id: int, in_laundry: bool, *, expected_status: bool | None = None
) -> None:
    if clothing_id < 1:
        raise ValueError("Clothing item ID must be positive.")
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        with connection:
            status_condition = ""
            parameters: tuple[int, ...] = (int(in_laundry), int(in_laundry), clothing_id)
            if expected_status is not None:
                status_condition = " AND in_laundry = ?"
                parameters += (int(expected_status),)
            result = connection.execute(
                f"""
                UPDATE clothes
                SET in_laundry = ?, wear_count = CASE WHEN ? = 0 THEN 0 ELSE wear_count END
                WHERE id = ?{status_condition}
                """,
                parameters,
            )
            if result.rowcount != 1:
                exists = connection.execute(
                    "SELECT 1 FROM clothes WHERE id = ?", (clothing_id,)
                ).fetchone()
                if exists:
                    raise ValueError("This item's laundry status has changed. Refresh and try again.")
                raise ValueError(f"Clothing item {clothing_id} does not exist.")
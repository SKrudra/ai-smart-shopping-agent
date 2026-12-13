# db.py
import sqlite3
from contextlib import closing

DB_PATH = "agent.db"
MAX_MEMORY_MESSAGES = 40


def get_products() -> list[dict[str, object]]:
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT id, name, description, price FROM products"
        ).fetchall()

    return [
        {
            "id": row["id"],
            "name": row["name"],
            "description": row["description"],
            "price": row["price"],
        }
        for row in rows
    ]


def load_memory(limit: int = 12) -> list[dict[str, str]]:
    if limit <= 0:
        return []

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT role, content FROM conversation_memory
            ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [
        {"role": row["role"], "content": row["content"]}
        for row in reversed(rows)
    ]


def save_memory(role: str, content: str) -> None:
    if role not in {"user", "assistant"}:
        raise ValueError("Conversation memory role must be user or assistant.")

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute(
            "INSERT INTO conversation_memory (role, content) VALUES (?, ?)",
            (role, content),
        )
        connection.execute(
            """
            DELETE FROM conversation_memory
            WHERE id NOT IN (
                SELECT id FROM conversation_memory ORDER BY id DESC LIMIT ?
            )
            """,
            (MAX_MEMORY_MESSAGES,),
        )
        connection.commit()


def clear_memory() -> None:
    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("DELETE FROM conversation_memory")
        connection.commit()


def init_db():
    """Create tables if they don't exist."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Users (id, name, email)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL
        )
    """)

    # Products (id, name, description, price)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL
        )
    """)

    # Orders (id, user_id, product_id, quantity, status)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS conversation_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
#!/usr/bin/env python3
"""
seed_products.py – populate the `products` table in agent.db with a few starter rows.

Run:
    python seed_products.py

After that you can start the chatbot (`python run.py`) and have ready‑made product data to search.
"""

import sqlite3
from pathlib import Path

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
DB_PATH = Path("agent.db")          # same folder as this script
INIT_CMD = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    price REAL
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);
"""

# ----------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------
def init_db() -> None:
    """Create the three tables (if they do not already exist)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.executescript(INIT_CMD)   # one‑time script; creates tables and foreign keys
    conn.commit()
    conn.close()

def seed_new_products() -> None:
    """
    Insert a few sample products.

    The list below can be replaced with any data you like.
    Each entry is a dict: {name, description, price: float}
    """
    # You could also load this from a CSV/DB/etc. just change the source line.
    new_products = [
        {
            "name": "Apple iPhone 14 Pro",
            "description": "New 2024 model with A16 Bionic chip, advanced camera and USB‑C.",
            "price": 1099.99,
        },
        {
            "name": "Samsung Galaxy S24 Ultra",
            "description": "Flip 120 Hz OLED display, 500 MP main sensor, S‑Pen support.",
            "price": 1199.00,
        },
        {
            "name": "Nvidia GeForce RTX 4060",
            "description": "GPU with 12 GB VRAM for gaming, AI and content creation.",
            "price": 599.00,
        },
        {
            "name": "Acme Coffee Makers – 12‑cup drip",
            "description": "Premium stainless‑steel drip brewer, one‑tap refill.",
            "price": 79.00,
        },
        {
            "name": "Organic Cotton T‑Shirt (M)",
            "description": "100 % organic cotton, soft microfiber finish.",
            "price": 25.00,
        },
    ]

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    for p in new_products:
        cur.execute(
            "INSERT INTO products (name, description, price) VALUES (?, ?, ?)",
            (p["name"], p.get("description", ""), float(p.get("price", 0.0))),
        )
    conn.commit()
    conn.close()
    print(f"Seeded {len(new_products)} product rows in 'agent.db'.")

if __name__ == "__main__":
    # 1️⃣ Make sure tables exist
    init_db()
    # 2️⃣ Fill the product table with seed data
    seed_new_products()
    print("✅  Seed complete. You can now start the chatbot or run a search.")
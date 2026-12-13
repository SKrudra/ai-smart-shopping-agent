# order_agent.py
import sqlite3

DB_PATH = "agent.db"

def place_order(user_id, product_id, quantity, status="Placed"):
    """
    Insert a new row into `orders`. `user_id` & `product_id` are taken from caller.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO orders (user_id, product_id, quantity, status) VALUES (?, ?, ?, ?)",
        (user_id, product_id, quantity, status),
    )
    conn.commit()
    conn.close()
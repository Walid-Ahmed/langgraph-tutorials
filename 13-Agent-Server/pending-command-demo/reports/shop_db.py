# The shop's sales database for Chapter 16's reports agent.
#
# The cart in this folder keeps one shopper's cart in a thread. A shop owner
# asks different questions: how much did we sell last month, who buys most?
# Those answers live in a sales database, so this file builds a small SQLite
# one (reports/shop.db) from the same three products, with five months of
# made-up orders. A fixed random seed means everyone gets the same numbers.
# The built file ships in the repo; run this to rebuild it.
#
# Why this matters:
# - The comments inside CREATE TABLE are saved by SQLite with the table, so
#   the agent reads them with the schema. They are the only place the model
#   learns that a refunded order is not revenue, and that counting rows of
#   order_items counts products, not orders.
# - open_read_only() opens the file so that SQLite itself refuses any write,
#   a second lock behind the agent's own SELECT-only check.
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python -m reports.shop_db
#
# Expected: "Built reports/shop.db: 6 customers, 3 products, 90 orders".
# open_read_only() rebuilds the file if it is missing.

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from server.catalog import PRODUCTS

DB_PATH = Path(__file__).parent / "shop.db"

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL
);
CREATE TABLE products (
    id TEXT PRIMARY KEY,   -- e.g. 'mug-blue', the same ids the cart uses
    name TEXT NOT NULL,
    price INTEGER NOT NULL -- whole dollars
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    placed_on TEXT NOT NULL, -- 'YYYY-MM-DD'
    status TEXT NOT NULL     -- 'placed' or 'refunded'; refunded orders are not revenue
);
CREATE TABLE order_items ( -- one row per product in an order; count orders with COUNT(DISTINCT order_id)
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id TEXT NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price INTEGER NOT NULL -- whole dollars paid per item
);
"""

CUSTOMERS = [
    (1, "Amira", "Cairo"),
    (2, "Omar", "Alexandria"),
    (3, "Lina", "Amman"),
    (4, "Karim", "Cairo"),
    (5, "Sara", "Dubai"),
    (6, "Youssef", "Giza"),
]


def build(path: Path = DB_PATH) -> None:
    """Create the database with the same made-up orders every time."""
    path.unlink(missing_ok=True)
    rng = random.Random(16)  # fixed seed: the same orders on every machine
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?)", CUSTOMERS)
    conn.executemany(
        "INSERT INTO products VALUES (?, ?, ?)",
        [(pid, p["name"], p["price"]) for pid, p in PRODUCTS.items()],
    )
    first_day = date(2026, 7, 1)
    for order_id in range(1, 91):
        placed_on = first_day + timedelta(days=rng.randrange(153))  # July to November
        status = "refunded" if rng.random() < 0.1 else "placed"
        customer_id = rng.choice(CUSTOMERS)[0]
        conn.execute(
            "INSERT INTO orders VALUES (?, ?, ?, ?)",
            (order_id, customer_id, placed_on.isoformat(), status),
        )
        for product_id in rng.sample(list(PRODUCTS), rng.randint(1, 2)):
            conn.execute(
                "INSERT INTO order_items VALUES (?, ?, ?, ?)",
                (order_id, product_id, rng.randint(1, 3), PRODUCTS[product_id]["price"]),
            )
    conn.commit()
    conn.close()


def open_read_only(path: Path = DB_PATH) -> sqlite3.Connection:
    """Open the database so that SQLite refuses every write, whatever the SQL says."""
    if not path.exists():
        build(path)
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


if __name__ == "__main__":
    build()
    conn = open_read_only()
    counts = [conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("customers", "products", "orders")]
    print(f"Built reports/shop.db: {counts[0]} customers, {counts[1]} products, {counts[2]} orders")

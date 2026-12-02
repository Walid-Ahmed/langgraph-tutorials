# Send three bad queries straight to the reports agent's check, no model.
#
# check_query() is a plain function in reports/graph.py, so you can test the
# guard without an API key: a write, a made-up column, a second statement
# hidden behind a harmless SELECT, and a write tucked inside a WITH.
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python -m reports.check_demo
#
# Expected: four rejections, one per query, then the last line shows that the
# read-only connection refuses a write even when the check is skipped.

import sqlite3

from reports.graph import check_query
from reports.shop_db import open_read_only

bad_queries = [
    "DELETE FROM orders WHERE status = 'refunded'",
    "SELECT name, age FROM customers",
    "SELECT * FROM orders; DROP TABLE orders",
    "WITH old AS (SELECT id FROM orders) DELETE FROM orders WHERE id IN old",
]
for sql in bad_queries:
    print(f"{sql}\n  -> {check_query(sql)}")

# The second lock: even with no check at all, SQLite won't write.
with open_read_only() as conn:
    try:
        conn.execute("DELETE FROM orders")
    except sqlite3.Error as error:
        print(f"Read-only connection: {error}")

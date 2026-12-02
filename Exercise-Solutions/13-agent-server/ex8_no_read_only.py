# Exercise 16.8 — break it on purpose: open the sales database without mode=ro.
#
# The reports agent has two locks: check_query() refuses SQL that writes, and
# open_read_only() opens the file so that SQLite refuses writes too. This
# script skips the check and sends one DELETE through each kind of
# connection, on a copy of the database so the real one is never touched.
#
# Why this matters:
# - A word list can miss a write. The read-only connection is the lock that
#   holds anyway; without it, one bad query empties a table.
#
# Before you run this:
#    python -m pip install -e ".[reports]"
#    from 13-Agent-Server/pending-command-demo/
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python ../../Exercise-Solutions/13-agent-server/ex8_no_read_only.py
#
# Expected:
#    mode=ro: attempt to write a readonly database
#    without mode=ro: orders left = 0

import shutil
import sqlite3
import tempfile
from pathlib import Path

from reports.shop_db import DB_PATH

copy = Path(tempfile.mkdtemp()) / "shop.db"
shutil.copy(DB_PATH, copy)  # work on a copy: the real database stays whole

# The agent's connection: SQLite refuses the write.
with sqlite3.connect(f"file:{copy}?mode=ro", uri=True) as conn:
    try:
        conn.execute("DELETE FROM orders")
    except sqlite3.Error as error:
        print(f"mode=ro: {error}")

# The same line with mode=ro removed: the delete goes through and is committed
# when the with block ends.
with sqlite3.connect(f"file:{copy}", uri=True) as conn:
    conn.execute("DELETE FROM orders")
with sqlite3.connect(copy) as conn:
    print(f"without mode=ro: orders left = {conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0]}")

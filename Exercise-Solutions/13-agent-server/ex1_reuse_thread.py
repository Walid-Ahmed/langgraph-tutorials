# Exercise 16.1 — one shopper's thread keeps the cart; a new thread starts empty.
#
# This script adds a blue mug twice on one thread, then once on a new thread,
# and prints both carts. It demonstrates that the cart is per thread.
#
# Why this matters:
# - The two adds are separate runs. The second one sees the first only
#   because it names the same thread id.
# - It does not edit the chapter's graph.
#
# Before you run this:
# 1. From 13-Agent-Server/pending-command-demo/:
#       langgraph dev --no-browser
# 2. Use that folder's virtual environment (it has langgraph-sdk). No API key.
#
# Run it with (from the repository root, server already up):
#    13-Agent-Server/pending-command-demo/.venv/bin/python Exercise-Solutions/13-agent-server/ex1_reuse_thread.py
#
# Expected:
#    same thread {'items': {'mug-blue': 2}, 'total': 24}
#    new thread {'items': {'mug-blue': 1}, 'total': 12}

import os
import sys

# Lets this file import the chapter's clients/common.py from another folder.
sys.path.insert(
    0,
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
        "13-Agent-Server",
        "pending-command-demo",
        "clients",
    ),
)

from common import client, run_command  # noqa: E402

add_mug = {"type": "ADD_ITEM", "product_id": "mug-blue"}

thread_id = client.threads.create()["thread_id"]
run_command(thread_id, add_mug)
state = run_command(thread_id, add_mug)
print("same thread", state["response"])

new_thread_id = client.threads.create()["thread_id"]
state = run_command(new_thread_id, add_mug)
print("new thread", state["response"])

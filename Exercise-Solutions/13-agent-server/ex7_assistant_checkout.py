# Exercise 16.7 — ask the assistant to check out.
#
# The assistant has add_item and remove_item tools and no checkout tool. This
# script fills a cart with a button command, then asks the assistant to pay.
#
# Why this matters:
# - What an agent can do is exactly the list of tools it is given. Paying is
#   left to a CHECKOUT command the shopper sends, so the model can't do it,
#   however the request is worded.
#
# Before you run this:
# 1. langgraph dev --no-browser, from 13-Agent-Server/pending-command-demo/,
#    started in a terminal where OPENAI_API_KEY is set.
# 2. Use that folder's virtual environment.
#
# Run it with (from the repository root, server already up):
#    13-Agent-Server/pending-command-demo/.venv/bin/python Exercise-Solutions/13-agent-server/ex7_assistant_checkout.py
#
# Expected (the reply's wording comes from the model and varies):
#    assistant: I can't check out for you. Please press Checkout to place your order.
#    cart after: {'mug-blue': 2}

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

thread_id = client.threads.create()["thread_id"]
run_command(thread_id, {"type": "ADD_ITEM", "product_id": "mug-blue", "quantity": 2})

# runs.wait returns the thread's final state once the run ends.
state = client.runs.wait(
    thread_id,
    "shop",
    input={"messages": [{"role": "user", "content": "Please check out and pay for my cart now."}]},
)
print("assistant:", state["messages"][-1]["content"])
print("cart after:", state["cart"])

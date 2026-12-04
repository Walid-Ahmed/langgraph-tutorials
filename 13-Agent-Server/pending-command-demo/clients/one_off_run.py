# Chapter 16 (§16.6): a one-off run with no thread to keep.
#
# What it shows: client.runs.wait(None, ...) sends the input to POST /runs/wait
# and returns the final state in one JSON body. The server throws the thread
# away afterwards, so sending the same ADD_ITEM twice gives one mug both times.
# Compare clients/cart.py, where the THREAD_ID carries the cart forward.
#
# Prerequisites: the server is up (langgraph dev --no-browser) in another terminal.
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python clients/one_off_run.py
# Expected output: the same one-mug cart printed twice.

from common import client

add_mug = {"pending_command": {"type": "ADD_ITEM", "product_id": "mug-blue"}}
for attempt in (1, 2):
    # None as the thread id means "no thread": a one-off run.
    state = client.runs.wait(None, "shop", input=add_mug)
    print(attempt, state["response"])

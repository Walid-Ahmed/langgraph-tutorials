# Press a cart button from the command line: send one command, print the reply.
#
# Each run is one click. Set THREAD_ID to keep clicking on the same shopper's
# thread; leave it unset and each run starts a new, empty cart.
#
# Before you run this:
# 1. langgraph dev --no-browser
#    from 13-Agent-Server/pending-command-demo/ (see server/graph.py).
#    No API key is needed: commands never call the model.
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python clients/cart.py ADD_ITEM mug-blue 2
#    export THREAD_ID="<the printed id>"
#    python clients/cart.py ADD_ITEM tote-bag
#    python clients/cart.py CHECKOUT
#
# Expected for the three runs on one thread:
#    {"items": {"mug-blue": 2}, "total": 24}
#    {"items": {"mug-blue": 2, "tote-bag": 1}, "total": 42}
#    {"status": "placed", "items": {"mug-blue": 2, "tote-bag": 1}, "total": 42}

import json
import sys

from common import get_thread_id, run_command

# sys.argv holds the words after the script name: a type, then optional product and quantity.
command_type, *rest = sys.argv[1:]
command = {"type": command_type}
if rest:
    command["product_id"] = rest[0]
if len(rest) > 1:
    command["quantity"] = int(rest[1])

thread_id = get_thread_id()
print(f"THREAD_ID={thread_id}")
state = run_command(thread_id, command)
# This is the last snapshot. The first one still has response set to None.
print(json.dumps(state["response"]))

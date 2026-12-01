# Send one chat message to the shop's assistant and print its reply as it streams.
#
# The input is only the new message. The thread supplies the earlier chat and
# the cart, and the assistant changes the cart through the same handlers the
# buttons use.
#
# Before you run this:
# 1. langgraph dev --no-browser, started in a terminal where OPENAI_API_KEY
#    is set (the server calls the model, not this script).
# 2. Optional: THREAD_ID to chat on a thread whose cart already has items.
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python clients/chat.py "add two of the blue mugs"
#
# Expected on a new thread (the sentence comes from the model and varies;
# the cart line comes from state and doesn't):
#    I've added two blue mugs to your cart. Press Checkout when you're ready.
#    cart: {"mug-blue": 2}

import json
import sys

from common import client, get_thread_id

message = sys.argv[1]
thread_id = get_thread_id()
print(f"THREAD_ID={thread_id}")
for part in client.runs.stream(
    thread_id,
    "shop",
    input={
        "messages": [{"role": "user", "content": message}],  # the new message only
        "pending_command": None,  # a command a failed run left would send this run to router
    },
    stream_mode="messages-tuple",
):
    if part.event == "error":
        raise RuntimeError(part.data)
    # Each messages event carries one piece of a message. Print the assistant's text only.
    if part.event == "messages":
        token, metadata = part.data
        if token["type"] == "AIMessageChunk":
            print(token["content"], end="", flush=True)
print()
# The cart lives in the thread's state, so read it from there after the run.
# The model's sentence is not the source of truth; this line is.
cart = client.threads.get_state(thread_id)["values"].get("cart", {})
print("cart:", json.dumps(cart))

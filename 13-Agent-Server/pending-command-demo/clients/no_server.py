# Way 1 from Chapter 16 (§16.4): run the shop graph in a plain script, with no
# server and no HTTP.
#
# What it shows: a command is ordinary state. Compile the same builder the
# server uses, this time with your own checkpointer, and send ADD_ITEM twice on
# one thread. The second call starts from the cart the first one saved.
#
# Prerequisites: python -m pip install -e .   (no API key: commands never call a model)
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python clients/no_server.py
# Expected output: {'items': {'mug-blue': 2}, 'total': 24}

from langgraph.checkpoint.memory import InMemorySaver
from server.graph import builder

graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "nightly-job"}}
add_mug = {"pending_command": {"type": "ADD_ITEM", "product_id": "mug-blue"}}
graph.invoke(add_mug, config)
state = graph.invoke(add_mug, config)
print(state["response"])  # {'items': {'mug-blue': 2}, 'total': 24}

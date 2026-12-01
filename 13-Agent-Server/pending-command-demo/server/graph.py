# The shop graph LangGraph Server runs for Chapter 16.
#
# One thread is one shopper. A run starts in one of two places:
# - a button sends a command in pending_command, and router calls the
#   matching handler, then clears the slot (no model, no API key);
# - the chat sends a new message, and the assistant agent answers, calling
#   the same handlers as tools (this part needs OPENAI_API_KEY).
#
# Why this matters:
# - One command is processed per run. The slot is not a queue.
# - Clearing happens in router's return. If the handler raises, this return
#   never runs, so the command can still be in the saved state.
# - No checkpointer is attached. LangGraph Server stores the thread. Calling
#   graph.invoke yourself would forget the thread between calls (Chapter 9).
#
# Before you run this:
# 1. From 13-Agent-Server/pending-command-demo/, with Python 3.12:
#       python3.12 -m venv .venv
#       source .venv/bin/activate
#       python -m pip install -e .
# 2. No API key and no database for the commands. The chat needs OPENAI_API_KEY.
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    langgraph dev --no-browser
#
# Then run:
#    python clients/cart.py ADD_ITEM mug-blue 2

from langgraph.graph import END, START, StateGraph

from server.assistant import assistant, cart_tools
from server.command_types import State
from server.handlers import HANDLERS


def router(state: State) -> State:
    """Call the handler for pending_command, then clear the slot."""
    command = state["pending_command"]
    handler = HANDLERS.get(command.get("type"))
    if handler is None:
        raise ValueError("Unknown command type")
    update = handler(state, command)
    # **update copies the handler's keys into a new dict. The clear comes after them,
    # so a handler cannot keep the command.
    return {**update, "pending_command": None}


def command_or_chat(state: State) -> str:
    """A run with a command goes to router; a run with a new message to the assistant."""
    return "router" if state.get("pending_command") else "assistant"


def after_assistant(state: State) -> str:
    """Loop through cart_tools while the model asks for tools (Chapter 7's agent loop)."""
    return "cart_tools" if state["messages"][-1].tool_calls else END


builder = StateGraph(State)
builder.add_node("router", router)
builder.add_node("assistant", assistant)
builder.add_node("cart_tools", cart_tools)
builder.add_conditional_edges(START, command_or_chat, ["router", "assistant"])
builder.add_edge("router", END)
builder.add_conditional_edges("assistant", after_assistant, ["cart_tools", END])
builder.add_edge("cart_tools", "assistant")
# The server owns persistence. Do not pass a checkpointer here.
graph = builder.compile()

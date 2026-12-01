# The shop's assistant: a small agent that changes the cart through the same
# handlers the buttons use.
#
# The model sees the catalog, not the cart, and can call two tools, add_item
# and remove_item. It cannot check out: that stays a button the shopper
# presses (a CHECKOUT command), because paying is the shopper's decision.
#
# Why this matters:
# - The tool functions below are schemas only. cart_tools turns each tool call
#   into a command and runs it through HANDLERS, so the agent and the buttons
#   can't disagree about what "add two blue mugs" does to a cart.
# - The model only confirms what it did. It never reports the cart: a real
#   run said "four mugs" for a cart of two, so the client prints the cart
#   from the thread's state, which is the truth.
# - The model is built inside the node, so the commands run with no API key.
#   Only a chat run needs OPENAI_API_KEY.
#
# Before you run a chat:
# 1. OPENAI_API_KEY in the environment of the terminal that runs
#    langgraph dev (export it, or put it in a .env file that you load).
#
# It is not run on its own. Run the shop with (from
# 13-Agent-Server/pending-command-demo/):
#    langgraph dev --no-browser
# then: python clients/chat.py "add two of the blue mugs"

import json

from langchain_core.messages import SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI

from server.catalog import PRODUCTS
from server.command_types import State
from server.handlers import HANDLERS


def add_item(product_id: str, quantity: int = 1) -> None:
    """Put quantity units of a product in the shopper's cart."""


def remove_item(product_id: str) -> None:
    """Take a product out of the shopper's cart."""


# Tool name -> the command it becomes. CHECKOUT is left out on purpose.
TOOL_COMMANDS = {"add_item": "ADD_ITEM", "remove_item": "REMOVE_ITEM"}

SYSTEM_PROMPT = (
    "You help a shopper fill their cart. Products (id: name, price): {catalog}. "
    "Use the tools to change the cart, then confirm what you did in one short "
    "sentence. Don't list the cart or its quantities: the shop shows the real "
    "cart. You can't check out: tell the shopper to press Checkout."
)


def make_model():
    """The tool-calling model. A function, so it is only built for chat runs."""
    return ChatOpenAI(model="gpt-4o-mini", temperature=0).bind_tools([add_item, remove_item])


def assistant(state: State) -> State:
    """Ask the model for the next step: tool calls, or the final answer."""
    catalog = ", ".join(f"{pid}: {p['name']} ${p['price']}" for pid, p in PRODUCTS.items())
    # No cart in the prompt: the tools change it, and the client shows it from state.
    prompt = SystemMessage(SYSTEM_PROMPT.format(catalog=catalog))
    reply = make_model().invoke([prompt, *state["messages"]])
    return {"messages": [reply]}


def cart_tools(state: State) -> State:
    """Run each tool call as a command, through the same handlers as a button."""
    current = dict(state)  # each call sees the cart the previous call left
    tool_messages = []
    for call in state["messages"][-1].tool_calls:
        command = {"type": TOOL_COMMANDS[call["name"]], **call["args"]}
        try:
            current.update(HANDLERS[command["type"]](current, command))
            result = current["response"]
        except ValueError as err:  # an unknown product goes back to the model
            result = {"error": str(err)}
        tool_messages.append(ToolMessage(json.dumps(result), tool_call_id=call["id"]))
    return {"cart": current.get("cart", {}), "messages": tool_messages}

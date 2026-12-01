# State for Chapter 16's shop graph. Imported by handlers.py, assistant.py and graph.py.
#
# One thread is one shopper's session. Commands from buttons and the
# assistant's chat both land on it, so they share the same cart.
#
# pending_command is one slot of application data. It is not
# langgraph.types.Command, and it is not the server API's top-level command
# field (that one resumes an interrupted run).
#
# total=False means a key may be absent. It does not fill in defaults and it
# does not check incoming JSON at runtime.
#
# It is not run on its own. Run the shop with (from
# 13-Agent-Server/pending-command-demo/):
#    langgraph dev --no-browser

from typing import Annotated, Literal

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class PendingCommand(TypedDict, total=False):
    # The key the router reads to pick a handler.
    type: Literal["ADD_ITEM", "REMOVE_ITEM", "CHECKOUT"]
    product_id: str  # ADD_ITEM and REMOVE_ITEM: a key of catalog.PRODUCTS
    quantity: int  # ADD_ITEM only; 1 when absent


class State(TypedDict, total=False):
    # One slot. None means empty. Not a queue, and not langgraph.types.Command.
    pending_command: PendingCommand | None
    # The reply to this run's command, for the client to read.
    response: dict | None
    # What this shopper has picked: product_id -> quantity. Kept per thread.
    cart: dict[str, int]
    # The assistant's chat. add_messages (Chapter 3) appends instead of replacing.
    messages: Annotated[list[AnyMessage], add_messages]

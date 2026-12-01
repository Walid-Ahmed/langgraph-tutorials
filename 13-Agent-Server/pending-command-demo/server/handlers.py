# Handlers for the shop's three commands. graph.py and assistant.py call them.
# They are plain functions, not graph nodes and not separate servers.
#
# Why this matters:
# - A button's command and the assistant's tool call end up in the same
#   function, so the cart has one set of rules however it is changed.
# - Each handler returns a partial update (Chapter 2): the new cart plus a
#   reply. It copies the cart before changing it, so the saved state is never
#   edited in place.
#
# It is not run on its own. Run the shop with (from
# 13-Agent-Server/pending-command-demo/):
#    langgraph dev --no-browser

from server.catalog import PRODUCTS
from server.command_types import PendingCommand, State


def cart_reply(cart: dict[str, int]) -> dict:
    """The cart as the client sees it: items and a total in dollars."""
    total = sum(PRODUCTS[product_id]["price"] * qty for product_id, qty in cart.items())
    return {"items": cart, "total": total}


def handle_add_item(state: State, command: PendingCommand) -> State:
    """Add quantity units of one product. An unknown product is an error."""
    product_id = command["product_id"]
    if product_id not in PRODUCTS:
        raise ValueError(f"Unknown product: {product_id}")
    cart = dict(state.get("cart", {}))  # a copy, not the saved dict
    cart[product_id] = cart.get(product_id, 0) + command.get("quantity", 1)
    return {"cart": cart, "response": cart_reply(cart)}


def handle_remove_item(state: State, command: PendingCommand) -> State:
    """Take one product out of the cart. Removing what isn't there is fine."""
    cart = dict(state.get("cart", {}))
    cart.pop(command["product_id"], None)
    return {"cart": cart, "response": cart_reply(cart)}


def handle_checkout(state: State, command: PendingCommand) -> State:
    """Turn the cart into an order and empty it. An empty cart can't check out."""
    cart = state.get("cart", {})
    if not cart:
        raise ValueError("Cart is empty")
    return {"cart": {}, "response": {"status": "placed", **cart_reply(cart)}}


# A new command is a new entry here, not a new node or a new edge.
HANDLERS = {
    "ADD_ITEM": handle_add_item,
    "REMOVE_ITEM": handle_remove_item,
    "CHECKOUT": handle_checkout,
}

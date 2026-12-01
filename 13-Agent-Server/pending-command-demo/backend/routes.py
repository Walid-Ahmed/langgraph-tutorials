# The URLs a shop page calls: the shelf, the shopper's cart, and checkout.
#
# GET /api/products is an endpoint and nothing more: the catalog is the same
# for everyone, so it needs no user, no thread and no graph run. The cart
# URLs check the user, pick that user's thread, and send a command into the
# same graph LangGraph Server ran in the first half of Chapter 16. The
# browser never sends a thread id and never sees the graph state.
#
# Before you run this:
#    python -m pip install -e ".[backend]"
#    from 13-Agent-Server/pending-command-demo/
#
# It is served by backend/app.py:
#    uvicorn backend.app:app --port 8000
#
# Expected (curl commands in README.md): GET /api/products lists three
# products with no token. POST /api/cart/items answers the cart, and each
# user has a separate cart.

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from backend.auth import current_user
from server.catalog import PRODUCTS

# Named api_router so it isn't confused with the graph's router node.
api_router = APIRouter(prefix="/api")


class AddItemIn(BaseModel):
    """What the Add to cart button sends."""

    product_id: str
    quantity: int = Field(default=1, ge=1, le=10)


class CartOut(BaseModel):
    """What the browser gets back. Not the graph state, only the reply."""

    items: dict[str, int]
    total: int


class OrderOut(CartOut):
    status: str


def thread_for(user_id: str) -> str:
    """One thread per user, chosen here, so a browser can't pick someone else's."""
    return f"shop-{user_id}"


async def run_command(request: Request, user_id: str, command: dict) -> dict:
    """Run one command on the user's thread and return the final state."""
    graph = request.app.state.graph
    # ainvoke returns only the final state, so there is no input snapshot to skip.
    final_state = await graph.ainvoke(
        {"pending_command": command, "response": None},
        config={"configurable": {"thread_id": thread_for(user_id)}},
    )
    if final_state.get("pending_command") is not None:
        raise RuntimeError("Command was not cleared")
    return final_state


@api_router.get("/products")
async def list_products() -> dict:
    # No Depends(current_user) and no graph: the shelf is the same for every shopper.
    return PRODUCTS


@api_router.post("/cart/items", response_model=CartOut)
# Depends(current_user): FastAPI calls current_user first and passes its result in as user_id.
async def add_item(
    item: AddItemIn, request: Request, user_id: str = Depends(current_user)
) -> CartOut:
    if item.product_id not in PRODUCTS:
        raise HTTPException(404, "No such product")
    command = {"type": "ADD_ITEM", "product_id": item.product_id, "quantity": item.quantity}
    state = await run_command(request, user_id, command)
    return CartOut(**state["response"])  # ** passes each key of the dict as a named argument


@api_router.post("/checkout", response_model=OrderOut)
async def checkout(request: Request, user_id: str = Depends(current_user)) -> OrderOut:
    try:
        state = await run_command(request, user_id, {"type": "CHECKOUT"})
    except ValueError as err:  # the handler refuses an empty cart
        raise HTTPException(409, str(err))
    return OrderOut(**state["response"])

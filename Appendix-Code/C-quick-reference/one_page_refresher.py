# one_page_refresher.py: the book's core LangGraph API in one small program (Appendix C, Listing C.1).
# A packing helper: a loop packs items one at a time, then the graph pauses
# for a person's OK before it finishes. Uses a reducer, a conditional edge with
# a mapping, a checkpointer, a thread_id, interrupt() and Command(resume=...).
# No API key needed. Run from the repository root:
#   python "Appendix-Code/C-quick-reference/one_page_refresher.py"

import operator
from typing import Annotated

from typing_extensions import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

ITEMS_TO_PACK = ["passport", "charger", "umbrella"]


class TripState(TypedDict):
    packed: Annotated[list[str], operator.add]  # reducer: new items are appended
    approved: bool                             # no reducer: a new value replaces the old


def pack_next(state: TripState) -> dict:
    next_item = ITEMS_TO_PACK[len(state["packed"])]
    return {"packed": [next_item]}  # a partial update: only this field changes


def route_after_packing(state: TripState) -> str:
    # A router returns a label; the mapping below turns the label into a node name.
    return "more" if len(state["packed"]) < len(ITEMS_TO_PACK) else "done"


def ask_person(state: TripState) -> dict:
    # interrupt() pauses the run here and hands the question to the caller.
    # The value passed to Command(resume=...) at the bottom becomes `answer`.
    answer = interrupt(f"Packed {state['packed']}. Ready to go?")
    return {"approved": answer == "yes"}


builder = StateGraph(TripState)
builder.add_node("pack_next", pack_next)
builder.add_node("ask_person", ask_person)
builder.add_edge(START, "pack_next")
mapping = {"more": "pack_next", "done": "ask_person"}  # label -> next node
builder.add_conditional_edges("pack_next", route_after_packing, mapping)
builder.add_edge("ask_person", END)
graph = builder.compile(checkpointer=InMemorySaver())  # interrupt() needs a checkpointer

config = {"configurable": {"thread_id": "trip-1"}}  # which saved conversation to use
initial_state = {"packed": [], "approved": False}

result = graph.invoke(initial_state, config)
print("Paused with:", result["__interrupt__"][0].value)

snapshot = graph.get_state(config)  # the saved checkpoint for this thread
print("Waiting at:", snapshot.next)

# The hard-coded "yes" stands in for a person clicking Approve in a real app.
result = graph.invoke(Command(resume="yes"), config)
print("Final state:", result)

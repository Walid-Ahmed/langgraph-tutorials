# Run from the repository root:
#   python "Exercise-Solutions/4-conditional-edges/ex5_command_help_desk.py"
#
# Exercise 4.5 — A help desk that routes itself (Appendix B, Listing B.11)
#
# What it shows: Command from §4.2 on a graph with no conditional edges at all.
# triage picks a desk and billing hands refunds off to a refunds desk, each by
# returning Command(update=..., goto=...). LangGraph reads the edges from the
# Command[Literal[...]] annotations. No API key needed.

from typing import Literal

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from typing_extensions import TypedDict


class State(TypedDict):
    request: str
    desk: str          # which desk is handling the request now
    path: list[str]    # every desk that touched it, in order
    reply: str


def triage(state: State) -> Command[Literal["billing", "tech"]]:
    """Decide where the request goes: update state AND route, in one return."""
    text = state["request"].lower()
    # any(...) is True if at least one of the three words appears in the text.
    desk = "billing" if any(w in text for w in ("invoice", "refund", "charge")) else "tech"
    return Command(
        update={"desk": desk, "path": ["triage"]},   # the state update...
        goto=desk,                                   # ...and the next node
    )


# "__end__" is the string that END stands for; the annotation lists every place billing may go.
def billing(state: State) -> Command[Literal["refunds", "__end__"]]:
    """Answer billing questions, or hand refunds off to the refunds desk."""
    if "refund" in state["request"].lower():
        return Command(update={"desk": "refunds", "path": state["path"] + ["billing"]},
                       goto="refunds")                                 # a handoff
    return Command(update={"path": state["path"] + ["billing"],
                           "reply": "Billing: we have corrected your invoice."},
                   goto=END)


def refunds(state: State) -> dict:
    return {"path": state["path"] + ["refunds"], "reply": "Refunds: your refund is on its way."}


def tech(state: State) -> dict:
    return {"path": state["path"] + ["tech"], "reply": "Tech: please update the app and retry."}


builder = StateGraph(State)
builder.add_node("triage", triage)
builder.add_node("billing", billing)
builder.add_node("refunds", refunds)            # plain nodes with ordinary returns
builder.add_node("tech", tech)
builder.add_edge(START, "triage")
builder.add_edge("refunds", END)
builder.add_edge("tech", END)
# No add_conditional_edges: triage and billing route themselves with Command.
graph = builder.compile()

for request in ["My invoice is wrong", "Please refund my order", "The app crashes on login"]:
    initial_state = {"request": request, "desk": "", "path": [], "reply": ""}
    result = graph.invoke(initial_state)
    # !r prints the request with its quotes; :28 pads it to 28 characters so the arrows line up.
    print(f"{request!r:28} -> {' -> '.join(result['path'])} -> END")
    print(f"{'':28}    {result['reply']}")

print("\nEdges LangGraph derived from the Command[Literal[...]] annotations:")
for edge in graph.get_graph().edges:
    print(f"  {edge.source} -> {edge.target}{'   (via Command)' if edge.conditional else ''}")

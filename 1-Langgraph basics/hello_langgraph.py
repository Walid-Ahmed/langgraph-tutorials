# Run from the repository root:
#   python "1-Langgraph basics/hello_langgraph.py"
#
# What it does:
#   The "hello world" of LangGraph: Chapter 1's Figure 1.4 as a running
#   program. Two nodes on a straight track — classify labels an email,
#   draft writes a reply — and the state carries both results to the end.
#
# What it demonstrates (Chapter 1 — the four words in code):
#   - state: a TypedDict with the three fields of Figure 1.4
#   - nodes: plain functions that return only the field they changed
#   - edges: START -> classify -> draft -> END
#   - compile() then invoke(): the map becomes a program you can run
#   Chapter 2 takes each of these lines apart, starting from an even
#   smaller graph (00_simple_graph.py).
#
# Prerequisites:
#   pip install -r requirements.txt   (no model, no API key, no network)
#
# Expected output:
#   {'email': 'Lunch Tue?', 'kind': 'meeting', 'reply': 'Sure, Tue!'}

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):                  # the baton: Figure 1.4's three fields
    email: str
    kind: str
    reply: str


def classify(state: State) -> dict:      # runner 1: label the email
    kind = "meeting" if "lunch" in state["email"].lower() else "other"
    return {"kind": kind}                # only the field it changed


def draft(state: State) -> dict:         # runner 2: write the reply
    if state["kind"] == "meeting":
        return {"reply": "Sure, Tue!"}
    return {"reply": "Thanks, noted."}


builder = StateGraph(State)              # the track
builder.add_node("classify", classify)
builder.add_node("draft", draft)
builder.add_edge(START, "classify")
builder.add_edge("classify", "draft")
builder.add_edge("draft", END)

graph = builder.compile()                # check the map, get a runnable graph
print(graph.invoke({"email": "Lunch Tue?"}))

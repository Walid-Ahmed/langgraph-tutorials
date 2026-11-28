# Run from the repository root:
#   python "1-Langgraph basics/00_simple_graph.py"
#
# What it does:
#   Chapter 1's one-node graph (hello_langgraph.py), as Chapter 2 explains it
#   line by line: one state schema, one node, START -> classify -> END. It
#   runs the same graph on two emails and saves a picture of it.
#
# What it demonstrates (book Chapter 2, Section 2.3):
#   - the state schema is the contract: two fields, email and kind
#   - a node returns only the field it changed; LangGraph merges it in
#   - compile() checks the wiring; invoke() returns the final state as a dict
#   - fixed wiring, variable data: two emails, same path, different results
#
# Prerequisites: pip install -r requirements.txt. No API key needed.
#
# Expected output (after the Mermaid text that plot_graph prints):
#   {'email': 'Lunch Tue?', 'kind': 'meeting'}
#   {'email': 'Your parcel has shipped', 'kind': 'other'}

import sys
from pathlib import Path

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

sys.path.append(str(Path(__file__).resolve().parents[1]))
from util import plot_graph


class State(TypedDict):
    email: str      # what comes in
    kind: str       # the label classify adds


def classify(state: State) -> dict:
    # A plain rule stands in for the model call Chapter 3 adds.
    kind = "meeting" if "lunch" in state["email"].lower() else "other"
    return {"kind": kind}           # only the field this node changed


def build_graph():
    graph = StateGraph(State)
    graph.add_node("classify", classify)
    graph.add_edge(START, "classify")
    graph.add_edge("classify", END)
    return graph.compile()


if __name__ == "__main__":
    app = build_graph()
    plot_graph(app)                 # prints Mermaid text, saves graph.png
    print(app.invoke({"email": "Lunch Tue?"}))
    print(app.invoke({"email": "Your parcel has shipped"}))

# 00_simple_graph.py: Chapter 1's email classifier, explained line by line in Chapter 2.
# Same graph as hello_langgraph.py, run on two emails: same path, different data.
# No API key needed. Run from the repository root:
#   python "1-Langgraph basics/00_simple_graph.py"

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    email: str      # what comes in
    kind: str       # the label classify adds


def classify(state: State) -> dict:
    kind = "meeting" if "lunch" in state["email"].lower() else "other"
    return {"kind": kind}           # only the field this node changed


graph = StateGraph(State)
graph.add_node("classify", classify)
graph.add_edge(START, "classify")
graph.add_edge("classify", END)
app = graph.compile()

initial_state = {"email": "Lunch Tue?"}
result = app.invoke(initial_state)
print(result)

second_state = {"email": "Your parcel has shipped"}
second_result = app.invoke(second_state)
print(second_result)

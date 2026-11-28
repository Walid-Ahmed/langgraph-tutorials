# hello_langgraph.py: your first graph (Chapter 1, Listing 1.1).
# One state with two fields, one node that labels an email, START -> classify -> END.
# No API key needed. Run from the repository root:
#   python "1-Langgraph basics/hello_langgraph.py"

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):                  # the state: two fields
    email: str
    kind: str

def classify(state: State) -> dict:      # the one node: label the email
    kind = "meeting" if "lunch" in state["email"].lower() else "other"
    return {"kind": kind}                # only the field it changed

graph = StateGraph(State)                # the graph builder
graph.add_node("classify", classify)
graph.add_edge(START, "classify")
graph.add_edge("classify", END)
app = graph.compile()                    # check the map, get a runnable app

initial_state = {"email": "Lunch Tue?"}  # the state the run starts with
result = app.invoke(initial_state)       # run the graph; get the final state
print(result)

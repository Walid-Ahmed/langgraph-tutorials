# Run from the repository root:
#   python "1-Langgraph basics/hello_langgraph.py"
#
# What it does:
#   The "hello world" of LangGraph (Chapter 1, Listing 1.1): the first leg of
#   Figure 1.4 as a running program. One node, classify, labels an email, and
#   the state carries the label to the end.
#
# What it demonstrates (Chapter 1 — the four words in code):
#   - state: a TypedDict with two fields, email and kind
#   - node: a plain function that returns only the field it changed
#   - edges: START -> classify -> END
#   - compile() then invoke(): the map becomes a program you can run
#   - get_graph().draw_mermaid(): the graph draws itself as Mermaid text
#     (paste it into mermaid.live to see Figure 1.5); no install, no network
#   Chapter 2 explains each line (00_simple_graph.py), then puts two
#   nodes in a row (01_two_node_graph.py). Exercise 2.1 adds the draft node
#   to finish Figure 1.4.
#
# Prerequisites:
#   pip install -r requirements.txt   (no model, no API key, no network)
#
# Expected output:
#   {'email': 'Lunch Tue?', 'kind': 'meeting'}
#   then the Mermaid text: __start__ --> classify; classify --> __end__; ...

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
print(app.invoke({"email": "Lunch Tue?"}))

print(app.get_graph().draw_mermaid())    # the graph draws itself (Figure 1.5)

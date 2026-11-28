# 01_two_node_graph.py: two nodes, one shared state (Chapter 2, Section 2.4).
# Celsius to Fahrenheit in two steps: scale writes `scaled`, shift reads it and writes `fahrenheit`.
# No API key needed. Run from the repository root:
#   python "1-Langgraph basics/01_two_node_graph.py"

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class TempState(TypedDict):
    celsius: float       # the input
    scaled: float        # written by scale, read by shift
    fahrenheit: float    # the result


def scale(state: TempState) -> dict:
    return {"scaled": state["celsius"] * 9 / 5}


def shift(state: TempState) -> dict:
    return {"fahrenheit": state["scaled"] + 32}


graph = StateGraph(TempState)
graph.add_node("scale", scale)
graph.add_node("shift", shift)
graph.add_edge(START, "scale")
graph.add_edge("scale", "shift")     # the handoff
graph.add_edge("shift", END)
app = graph.compile()

initial_state = {"celsius": 25}
result = app.invoke(initial_state)
print(result)

second_state = {"celsius": 100}
second_result = app.invoke(second_state)
print(second_result)

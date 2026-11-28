# Run from the repository root:
#   python "Exercise-Solutions/1-basics/ex2_visited_nodes.py"
#
# Exercise 2.2 / 3.1 — Track the nodes visited
#
# Adds a `visited` list to Listing 2.6's Celsius graph; each node adds its
# own name. Without a reducer each return would replace the list (Exercise
# 2.2's surprise: you'd get ['shift']), so the field carries the `add`
# reducer from Chapter 3, which concatenates old and new lists instead.
#
# Expected output:
#   {'celsius': 25, 'scaled': 45.0, 'fahrenheit': 77.0, 'visited': ['scale', 'shift']}

from operator import add
from typing import Annotated

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class TempState(TypedDict):
    celsius: float
    scaled: float
    fahrenheit: float
    visited: Annotated[list, add]     # combine old + new by concatenation


def scale(state: TempState) -> dict:
    return {"scaled": state["celsius"] * 9 / 5, "visited": ["scale"]}


def shift(state: TempState) -> dict:
    return {"fahrenheit": state["scaled"] + 32, "visited": ["shift"]}


def main() -> None:
    graph = StateGraph(TempState)
    graph.add_node("scale", scale)
    graph.add_node("shift", shift)
    graph.add_edge(START, "scale")
    graph.add_edge("scale", "shift")
    graph.add_edge("shift", END)
    app = graph.compile()

    initial_state = {"celsius": 25, "visited": []}
    result = app.invoke(initial_state)
    print(result)


if __name__ == "__main__":
    main()

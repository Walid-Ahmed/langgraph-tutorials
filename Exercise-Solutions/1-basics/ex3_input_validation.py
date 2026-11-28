# Run from the repository root:
#   python "Exercise-Solutions/1-basics/ex3_input_validation.py"
#
# Exercise 2.3 — Validate the input with a conditional edge
#
# validate runs first. A temperature below absolute zero (-273.15 °C) gets
# an error and goes straight to END; anything else continues to convert.
#
# Expected output:
#   celsius=25   -> {'celsius': 25, 'fahrenheit': 77.0}
#   celsius=-300 -> {'celsius': -300, 'error': 'below absolute zero'}

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class TempState(TypedDict):
    celsius: float
    fahrenheit: float
    error: str          # new field: written only by validate


def validate(state: TempState) -> dict:
    if state["celsius"] < -273.15:
        return {"error": "below absolute zero"}
    return {}                                   # nothing to change


def route_after_validate(state: TempState) -> str:
    # A router reads the state and returns a key; the mapping below turns it into a node.
    return "error" if "error" in state else "ok"


def convert(state: TempState) -> dict:
    return {"fahrenheit": state["celsius"] * 9 / 5 + 32}


def main() -> None:
    graph = StateGraph(TempState)
    graph.add_node("validate", validate)
    graph.add_node("convert", convert)
    graph.add_edge(START, "validate")
    mapping = {"ok": "convert", "error": END}      # key from the router -> next node
    graph.add_conditional_edges("validate", route_after_validate, mapping)
    graph.add_edge("convert", END)
    app = graph.compile()

    valid_state = {"celsius": 25}
    valid_result = app.invoke(valid_state)
    print("celsius=25   ->", valid_result)

    invalid_state = {"celsius": -300}
    invalid_result = app.invoke(invalid_state)
    print("celsius=-300 ->", invalid_result)


if __name__ == "__main__":
    main()

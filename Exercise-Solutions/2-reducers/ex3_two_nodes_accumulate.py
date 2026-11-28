# Run from the repository root:
#   python "Exercise-Solutions/2-reducers/ex3_two_nodes_accumulate.py"
#
# Exercise 3 — Accumulate count across two nodes
#
# Both node_a and node_b return {"count": 5}.
# The custom_increment reducer adds values, so the final count is 10.
# This shows reducers apply across every node update, not just the last one.

import sys
from pathlib import Path
from typing import Annotated
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END

sys.path.append(str(Path(__file__).resolve().parents[2]))
from util import plot_graph


def custom_increment(current: int, new: int) -> int:
    return current + new


class State(TypedDict):
    count: Annotated[int, custom_increment]


def node_a(state: State) -> dict:
    print(f"node_a: count before = {state['count']}, returning 5")
    return {"count": 5}


def node_b(state: State) -> dict:
    print(f"node_b: count before = {state['count']}, returning 5")
    return {"count": 5}


def main() -> None:
    graph = StateGraph(State)
    graph.add_node("node_a", node_a)
    graph.add_node("node_b", node_b)

    graph.add_edge(START, "node_a")
    graph.add_edge("node_a", "node_b")
    graph.add_edge("node_b", END)

    app = graph.compile()
    plot_graph(app)

    initial_state = {"count": 0}
    result = app.invoke(initial_state)
    print(f"Final count: {result['count']}")
    assert result["count"] == 10, f"Expected 10, got {result['count']}"


if __name__ == "__main__":
    main()

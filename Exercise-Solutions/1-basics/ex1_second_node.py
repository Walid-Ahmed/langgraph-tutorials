# Run from the repository root:
#   python "Exercise-Solutions/1-basics/ex1_second_node.py"
#
# Exercise 2.1 — Finish Figure 1.4: add a second node
#
# Grows Chapter 1's one-node graph (hello_langgraph.py) by one node,
# the same way Listing 2.2 grows convert into scale -> shift:
# draft reads the `kind` that classify wrote and returns a reply.
# Path: START -> classify -> draft -> END
#
# Expected output:
#   {'email': 'Lunch Tue?', 'kind': 'meeting', 'reply': 'Sure, Tue!'}
#   {'email': 'Your parcel has shipped', 'kind': 'other', 'reply': 'Thanks, noted.'}

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    email: str
    kind: str       # written by classify, read by draft
    reply: str      # new field: written by draft


def classify(state: State) -> dict:
    kind = "meeting" if "lunch" in state["email"].lower() else "other"
    return {"kind": kind}


def draft(state: State) -> dict:
    # `kind` is guaranteed to be there: the edge classify -> draft ran classify first.
    if state["kind"] == "meeting":
        return {"reply": "Sure, Tue!"}
    return {"reply": "Thanks, noted."}


def main() -> None:
    graph = StateGraph(State)
    graph.add_node("classify", classify)
    graph.add_node("draft", draft)
    graph.add_edge(START, "classify")
    graph.add_edge("classify", "draft")     # was: classify -> END
    graph.add_edge("draft", END)
    app = graph.compile()

    initial_state = {"email": "Lunch Tue?"}
    result = app.invoke(initial_state)
    print(result)

    second_state = {"email": "Your parcel has shipped"}
    second_result = app.invoke(second_state)
    print(second_result)


if __name__ == "__main__":
    main()

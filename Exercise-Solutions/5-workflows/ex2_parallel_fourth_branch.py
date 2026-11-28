# Run from the repository root:
#   python "Exercise-Solutions/5-workflows/ex2_parallel_fourth_branch.py"
#
# What it does:
#   Exercise 5.3: adds a fourth parallel branch, divide, to the add/subtract/
#   multiply fan-out in 5-Workflows/03a_parallel_math.py (book Listing 5.5).
#   The new branch needs a new state field, a new node, one fan-out edge from
#   START and one fan-in edge into combine, plus a line in combine's summary.
#
# What it demonstrates:
#   - adding a branch to a static fan-out touches the state, the nodes and two edges
#   - the new branch owns a distinct field (quotient), so the four branches run
#     in the same step with nothing to merge and no reducer
#
# Prerequisites: `pip install -r requirements.txt`. No API key, no model call.
#
# Expected output:
#   summary: sum=9, difference=3, product=18, quotient=2.0
#   step by step: add, divide, multiply and subtract in one step (any order), then combine

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class MathState(TypedDict):
    x: float
    y: float
    total: float
    difference: float
    product: float
    quotient: float     # new: written only by divide
    summary: str


def add_node(state: MathState) -> dict:
    return {"total": state["x"] + state["y"]}


def subtract_node(state: MathState) -> dict:
    return {"difference": state["x"] - state["y"]}


def multiply_node(state: MathState) -> dict:
    return {"product": state["x"] * state["y"]}


def divide_node(state: MathState) -> dict:
    # The fourth branch: like the others, it returns only its own field.
    return {"quotient": state["x"] / state["y"]}


def combine_node(state: MathState) -> dict:
    return {"summary": f"sum={state['total']}, difference={state['difference']}, "
                       f"product={state['product']}, quotient={state['quotient']}"}


graph = StateGraph(MathState)
graph.add_node("add", add_node)
graph.add_node("subtract", subtract_node)
graph.add_node("multiply", multiply_node)
graph.add_node("divide", divide_node)
graph.add_node("combine", combine_node)
for branch in ("add", "subtract", "multiply", "divide"):
    graph.add_edge(START, branch)       # fan-out: four branches start together
    graph.add_edge(branch, "combine")   # fan-in: combine waits for all four
graph.add_edge("combine", END)
app = graph.compile()


if __name__ == "__main__":
    initial_state = {"x": 6, "y": 3}
    result = app.invoke(initial_state)
    print("summary:", result["summary"])
    print("\nstep by step (stream_mode='updates'):")
    for update in app.stream({"x": 6, "y": 3}, stream_mode="updates"):
        print(" ", update)

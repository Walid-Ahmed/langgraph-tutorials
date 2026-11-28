# 03a_parallel_math.py: three branches in parallel, one node to combine them (Chapter 5, section 5.5).
# add, subtract and multiply run in the same step; combine waits for all three. No model.
# No API key needed. Run from the repository root:
#   python "5-Workflows/03a_parallel_math.py"

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class MathState(TypedDict):
    x: float
    y: float
    total: float        # written only by add
    difference: float   # written only by subtract
    product: float      # written only by multiply
    summary: str        # written only by combine


def add_node(state: MathState) -> dict:
    return {"total": state["x"] + state["y"]}

def subtract_node(state: MathState) -> dict:
    return {"difference": state["x"] - state["y"]}

def multiply_node(state: MathState) -> dict:
    return {"product": state["x"] * state["y"]}

def combine_node(state: MathState) -> dict:
    return {"summary": f"sum={state['total']}, difference={state['difference']}, "
                       f"product={state['product']}"}


graph = StateGraph(MathState)
graph.add_node("add", add_node)
graph.add_node("subtract", subtract_node)
graph.add_node("multiply", multiply_node)
graph.add_node("combine", combine_node)
for branch in ("add", "subtract", "multiply"):
    graph.add_edge(START, branch)       # fan-out: all three start together
    graph.add_edge(branch, "combine")   # fan-in: combine waits for all three
graph.add_edge("combine", END)
app = graph.compile()

initial_state = {"x": 6, "y": 3}
result = app.invoke(initial_state)
print("final state:", result)

print("\nstep by step (stream_mode='updates'):")
# stream() is invoke() step by step: it yields {node: update} as each node finishes.
for update in app.stream(initial_state, stream_mode="updates"):
    print(" ", update)

# 03b_parallel_shared_field.py: three parallel nodes writing one shared field (Chapter 5, section 5.5).
# Without a reducer LangGraph raises InvalidUpdateError; with operator.add every write is kept.
# No API key needed. Run from the repository root:
#   python "5-Workflows/03b_parallel_shared_field.py"

from operator import add
from typing import Annotated

from langgraph.errors import InvalidUpdateError
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class SharedNoReducer(TypedDict):
    x: float
    y: float
    results: list[str]                     # no reducer: one value per step, please


class SharedWithReducer(TypedDict):
    x: float
    y: float
    results: Annotated[list[str], add]     # reducer: concatenate every write


def add_line(state) -> dict:
    return {"results": [f"{state['x']} + {state['y']} = {state['x'] + state['y']}"]}


def subtract_line(state) -> dict:
    return {"results": [f"{state['x']} - {state['y']} = {state['x'] - state['y']}"]}


def multiply_line(state) -> dict:
    return {"results": [f"{state['x']} x {state['y']} = {state['x'] * state['y']}"]}


def build_shared_graph(schema):
    graph = StateGraph(schema)
    for name, fn in (("add", add_line), ("subtract", subtract_line), ("multiply", multiply_line)):
        graph.add_node(name, fn)
        graph.add_edge(START, name)
        graph.add_edge(name, END)
    return graph.compile()


initial_state = {"x": 6, "y": 3, "results": []}

print("shared field, no reducer:")
no_reducer = build_shared_graph(SharedNoReducer)
try:
    no_reducer.invoke(initial_state)
except InvalidUpdateError as error:
    print("  InvalidUpdateError:", str(error).splitlines()[0])

print("\nshared field, with reducer:")
with_reducer = build_shared_graph(SharedWithReducer)
result = with_reducer.invoke(initial_state)
print("  results:", result["results"])

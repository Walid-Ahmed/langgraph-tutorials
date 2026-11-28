# 00_custom_state_reducer.py: how checkpoints meet reducers (Chapter 9, section 9.4).
# foo has no reducer and is overwritten; bar uses add, so a second invoke on the same thread doubles it.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/01-state-snapshots/00_custom_state_reducer.py"

from operator import add
from typing import Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class State(TypedDict):
    foo: str                          # no reducer: overwritten each write
    bar: Annotated[list[str], add]    # reducer: concatenated, ["a"] + ["b"] = ["a", "b"]


def node_a(state: State) -> dict:
    return {"foo": "a", "bar": ["a"]}


def node_b(state: State) -> dict:
    return {"foo": "b", "bar": ["b"]}


builder = StateGraph(State)
builder.add_node("node_a", node_a)
builder.add_node("node_b", node_b)
builder.add_edge(START, "node_a")
builder.add_edge("node_a", "node_b")
builder.add_edge("node_b", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
initial_state = {"foo": "", "bar": []}


def print_history():
    """Every checkpoint on the thread, oldest first."""
    history = reversed(list(graph.get_state_history(config)))
    for step, snapshot in enumerate(history):
        print(f"  checkpoint {step} (next={snapshot.next or 'done'}): {snapshot.values}")


first_result = graph.invoke(initial_state, config)
print("after invoke #1:", first_result)
print_history()

second_result = graph.invoke(initial_state, config)       # same input, same thread
print("after invoke #2:", second_result)
print_history()

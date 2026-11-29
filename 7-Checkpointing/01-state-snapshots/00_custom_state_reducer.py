# 00_custom_state_reducer.py: how checkpoints meet reducers (Chapter 9, section 9.4).
# A short trip: current_city has no reducer and is overwritten; visited uses add, so a second
# invoke on the same thread doubles it.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/01-state-snapshots/00_custom_state_reducer.py"

from operator import add
from typing import Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class State(TypedDict):
    current_city: str                     # no reducer: overwritten each write
    visited: Annotated[list[str], add]    # reducer: concatenated, ["Cairo"] + ["Paris"]


def go_to_cairo(state: State) -> dict:
    return {"current_city": "Cairo", "visited": ["Cairo"]}


def go_to_paris(state: State) -> dict:
    return {"current_city": "Paris", "visited": ["Paris"]}


builder = StateGraph(State)
builder.add_node("go_to_cairo", go_to_cairo)
builder.add_node("go_to_paris", go_to_paris)
builder.add_edge(START, "go_to_cairo")
builder.add_edge("go_to_cairo", "go_to_paris")
builder.add_edge("go_to_paris", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
initial_state = {"current_city": "", "visited": []}

first_result = graph.invoke(initial_state, config)
print("after invoke #1:", first_result)

second_result = graph.invoke(initial_state, config)       # same input, same thread
print("after invoke #2:", second_result)

latest = graph.get_state(config)                          # the thread's newest checkpoint
print("latest next:", latest.next)                        # () because the run reached END

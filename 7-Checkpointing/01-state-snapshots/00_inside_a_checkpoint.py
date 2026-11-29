# 00_inside_a_checkpoint.py: look inside the checkpoints of one short run (Chapter 9, section 9.4).
# A two-stop trip; prints every checkpoint the run saved, then the latest one with get_state.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/01-state-snapshots/00_inside_a_checkpoint.py"

from operator import add
from typing import Annotated

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class State(TypedDict):
    current_city: str                     # no reducer: each stop overwrites it
    visited: Annotated[list[str], add]    # add reducer: each stop is appended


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
graph = builder.compile(checkpointer=MemorySaver())

config = {"configurable": {"thread_id": "1"}}
initial_state = {"current_city": "", "visited": []}
result = graph.invoke(initial_state, config)
print("result:", result)

# Every checkpoint this run saved. The history comes newest first, so reverse it.
history = list(graph.get_state_history(config))
for number, snapshot in enumerate(reversed(history)):
    print(f"checkpoint {number}: values={snapshot.values} next={snapshot.next}")

latest = graph.get_state(config)          # only the newest checkpoint
print("latest values:", latest.values)
print("latest next:", latest.next)        # () because the run reached END

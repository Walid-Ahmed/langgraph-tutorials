# 01_time_travel.py: replay and fork a run from an earlier checkpoint (Appendix G, Listing G.1).
# Double a number, then add ten; continue twice from the checkpoint between the two nodes.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/01-state-snapshots/01_time_travel.py"

from typing_extensions import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    value: int


def double(state: State) -> dict:
    print("  running double")
    return {"value": state["value"] * 2}


def add_ten(state: State) -> dict:
    print("  running add_ten")
    return {"value": state["value"] + 10}


builder = StateGraph(State)
builder.add_node("double", double)
builder.add_node("add_ten", add_ten)
builder.add_edge(START, "double")
builder.add_edge("double", "add_ten")
builder.add_edge("add_ten", END)
graph = builder.compile(checkpointer=MemorySaver())

config = {"configurable": {"thread_id": "time-travel-demo"}}

print("=== The original run ===")
initial_state = {"value": 5}
result = graph.invoke(initial_state, config)
print("result:", result)

# The history is newest first. Find the checkpoint whose next node is add_ten:
# it was saved after double finished and before add_ten started.
history = list(graph.get_state_history(config))
before_add_ten = next(s for s in history if s.next == ("add_ten",))
print("\ncheckpoint before add_ten holds:", before_add_ten.values)

print("\n=== Replay from that checkpoint ===")
replayed = graph.invoke(None, before_add_ten.config)
print("result:", replayed)

print("\n=== Fork: edit the saved value, then continue ===")
forked_config = graph.update_state(before_add_ten.config, {"value": 100})
forked = graph.invoke(None, forked_config)
print("result:", forked)

# The first run's checkpoint is unchanged: forking added to the history.
original = graph.get_state(before_add_ten.config)
checkpoint_count = len(list(graph.get_state_history(config)))
print("\noriginal checkpoint still holds:", original.values)
print("checkpoints on the thread now:", checkpoint_count)

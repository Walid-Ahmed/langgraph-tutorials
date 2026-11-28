# 00_simple_counter.py: the same one-node counter without and with a checkpointer (Chapter 9, section 9.2).
# Without one every run starts from scratch; with MemorySaver and one thread_id the count carries over.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/00_simple_counter.py"

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class State(TypedDict):
    count: int


def increment(state: State):
    return {"count": state["count"] + 1}


builder = StateGraph(State)
builder.add_node("increment", increment)
builder.add_edge(START, "increment")
builder.add_edge("increment", END)

# --- Part 1: WITHOUT a checkpointer -------------------------------
graph_no_memory = builder.compile()
print("=== Without checkpointer ===")
for i in range(3):
    initial_state = {"count": 0}                    # must re-seed every time
    result = graph_no_memory.invoke(initial_state)
    print(f"invoke {i + 1}: count = {result['count']}")

# --- Part 2: WITH MemorySaver + a fixed thread_id ----------------
graph_with_memory = builder.compile(checkpointer=MemorySaver())
config = {"configurable": {"thread_id": "counter-demo"}}
print("\n=== With MemorySaver ===")
for i in range(3):
    input_state = {"count": 0} if i == 0 else {}     # seed once, then let it restore
    result = graph_with_memory.invoke(input_state, config)
    print(f"invoke {i + 1}: count = {result['count']}")

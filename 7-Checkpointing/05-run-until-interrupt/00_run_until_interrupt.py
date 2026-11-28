# 00_run_until_interrupt.py: pause before a node, inspect, resume (Chapter 9, section 9.8).
# step_one runs, the graph stops before step_two, and invoke(None, config) continues from the checkpoint.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/05-run-until-interrupt/00_run_until_interrupt.py"

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class State(TypedDict):
    log: list[str]


def step_one(state: State) -> dict:
    print("step_one ran")
    return {"log": state["log"] + ["step_one"]}


def step_two(state: State) -> dict:
    print("step_two ran")
    return {"log": state["log"] + ["step_two"]}


builder = StateGraph(State)
builder.add_node("step_one", step_one)
builder.add_node("step_two", step_two)
builder.add_edge(START, "step_one")
builder.add_edge("step_one", "step_two")
builder.add_edge("step_two", END)

graph = builder.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["step_two"],        # planned pause, before this node
)
config = {"configurable": {"thread_id": "run-until-interrupt-demo"}}

print("=== Invoke #1: run until interrupt ===")
initial_state = {"log": []}
result = graph.invoke(initial_state, config)   # runs step_one, then STOPS

snapshot = graph.get_state(config)             # inspect the frozen pause
print("Saved values:", snapshot.values)
print("Next node to run:", snapshot.next)

print("\n=== Invoke #2: resume from interrupt ===")
final_state = graph.invoke(None, config)       # resume from the checkpoint
print("Final state:", final_state)

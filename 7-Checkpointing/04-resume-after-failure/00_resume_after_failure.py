# 00_resume_after_failure.py: a crashed run resumes from its last checkpoint (Chapter 9, section 9.8).
# step_two fails on its first call; invoke(None, config) picks up at step_two without re-running step_one.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/04-resume-after-failure/00_resume_after_failure.py"

from operator import add
from typing import Annotated

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class State(TypedDict):
    log: Annotated[list[str], add]


attempts_before_success = {"step_two": 1}   # fail once, then succeed


def step_one(state: State) -> dict:
    print("Running step_one")
    return {"log": ["step_one"]}


def step_two(state: State) -> dict:
    if attempts_before_success["step_two"] > 0:
        attempts_before_success["step_two"] -= 1
        print("Running step_two -> simulated crash!")
        raise RuntimeError("step_two failed (simulated)")
    print("Running step_two -> succeeds this time")
    return {"log": ["step_two"]}


def step_three(state: State) -> dict:
    print("Running step_three")
    return {"log": ["step_three"]}


builder = StateGraph(State)
builder.add_node("step_one", step_one)
builder.add_node("step_two", step_two)
builder.add_node("step_three", step_three)
builder.add_edge(START, "step_one")
builder.add_edge("step_one", "step_two")
builder.add_edge("step_two", "step_three")
builder.add_edge("step_three", END)
graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "resume-demo"}}

print("=== Attempt 1 ===")
initial_state = {"log": []}
try:
    graph.invoke(initial_state, config)
except RuntimeError as e:
    print(f"Graph crashed: {e}")

state = graph.get_state(config)
print(f"\nSaved log so far: {state.values['log']}")
print(f"Next node to run: {state.next}")

print("\n=== Attempt 2 (resume) ===")
result = graph.invoke(None, config)                 # <-- the resume idiom
print(f"\nFinal log: {result['log']}")

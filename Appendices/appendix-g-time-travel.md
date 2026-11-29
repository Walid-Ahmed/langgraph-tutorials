# Appendix G — Time Travel: Replay and Fork from a Checkpoint


In Chapter 9 you learned that a checkpoint saves two things, the state's *values* and the graph's *position*, and in §9.6 you read a whole run back with `get_state_history`. A history you can read is useful. A history you can *restart from* is more so. Because every snapshot has its own `checkpoint_id`, you can hand any of them back to `invoke`, and the graph continues from that point as if the later steps had never happened.

**Example: double a number, then add ten.** Picture a long run that went wrong at step seven of ten because one value was off. You don't want to rerun steps one to six; you want to go back to the checkpoint just before the mistake, fix the value, and carry on. A tiny stand-in shows how: two plain nodes and no model. The program runs the graph once, picks the checkpoint saved between the two nodes, and continues from it twice: once unchanged, and once after editing the saved value.

**Listing G.1** — *Replay and fork from a saved checkpoint. (Repo: `7-Checkpointing/01-state-snapshots/01_time_travel.py`.)*
```python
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
```

```bash
python "7-Checkpointing/01-state-snapshots/01_time_travel.py"
```

**Output:**
```text
=== The original run ===
  running double
  running add_ten
result: {'value': 20}

checkpoint before add_ten holds: {'value': 10}

=== Replay from that checkpoint ===
  running add_ten
result: {'value': 20}

=== Fork: edit the saved value, then continue ===
  running add_ten
result: {'value': 110}

original checkpoint still holds: {'value': 10}
checkpoints on the thread now: 8
```

![The original run saves a checkpoint with value 5, then one with value 10 and next add_ten, then one with value 20. A replay arrow leaves the middle checkpoint and runs add_ten again to reach 20. A fork arrow leaves the same checkpoint, creates a new checkpoint with value 100, and runs add_ten to reach 110.](figures/chapter-09/fig-9-8-time-travel.png)

**Figure G.1** — *Replay and fork. Both start from a saved checkpoint; a replay continues unchanged, a fork edits the saved state first.*

Now let's go through Listing G.1. **A replay re-runs only what comes after the checkpoint.** `running double` appears once, in the original run. Both later runs start at `add_ten`, because that's what the checkpoint's `next` says.

**A fork is an edit plus a replay.** `update_state` is the same call §9.8 used to record a human's decision. Here it writes a new checkpoint holding `value = 100` and returns its config; continuing from there gives 110.

**History is added to, never rewritten.** The original checkpoint still holds 10, and the thread has more checkpoints than before. Nothing was lost by trying something else.

This is how you debug an agent that went wrong at step seven: go back to step six, change one value, and run forward again, without paying for steps one to five.

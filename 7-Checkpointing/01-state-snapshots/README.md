# State Snapshots and Reducers

This mini-section shows what a checkpointer actually stores and how restored state merges with new input.

| File | What it proves |
|---|---|
| [`00_inside_a_checkpoint.py`](00_inside_a_checkpoint.py) | what a checkpoint holds: every snapshot's values and next, then the latest with `get_state` |
| [`01_time_travel.py`](01_time_travel.py) | continue from an earlier checkpoint: unchanged (replay) or after editing the saved state (fork); the book covers it in Appendix G |

## Why This Belongs in Checkpointing

Checkpointing is not only "remembering messages." It restores the previous graph state, then merges the new input using the state's update rules.

```text
restored checkpoint state
+ new invoke input
+ reducer rules
= next state
```

That is why reducers matter here:

```text
field without reducer → overwritten
field with reducer    → accumulated/combined
```

## Run

From the repo root:

```bash
python "7-Checkpointing/01-state-snapshots/00_inside_a_checkpoint.py"
python "7-Checkpointing/01-state-snapshots/01_time_travel.py"
```

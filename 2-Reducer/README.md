# Reducers

Code for Chapter 3 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** nothing. No API key.

| File | What it shows |
|---|---|
| [`01_state_without_reducer.py`](01_state_without_reducer.py) | The default merge rule: a node's update replaces the field. |
| [`02_custom_reducer.py`](02_custom_reducer.py) | Reducers declared on the state schema. |
| [`03_messages_reducer.py`](03_messages_reducer.py) | The add_messages reducer. |
| [`04_messages_update_by_id.py`](04_messages_update_by_id.py) | Add_messages called directly: append, replace by id, remove. |

Run any of them from the repository root, for example:

```bash
python "2-Reducer/01_state_without_reducer.py"
```

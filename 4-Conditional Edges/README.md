# Conditional edges

Code for Chapter 4 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY` for `06_retry_loop.py` and `07_friday_inbox.py`; the others need no key.

| File | What it shows |
|---|---|
| [`05_conditional_edges.py`](05_conditional_edges.py) | A branch: a router picks the next node. |
| [`05a_label_mapping.py`](05a_label_mapping.py) | A router that returns keys, and a mapping that turns them into node names. |
| [`06_retry_loop.py`](06_retry_loop.py) | A review loop where a model revises the draft. |
| [`07_friday_inbox.py`](07_friday_inbox.py) | Chapter 1's Friday inbox, one email at a time. |

Run any of them from the repository root, for example:

```bash
python "4-Conditional Edges/05_conditional_edges.py"
```

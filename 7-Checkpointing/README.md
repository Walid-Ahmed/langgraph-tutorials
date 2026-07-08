# Checkpointing

Code for Chapter 9 and Appendix G of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY` for the chat, document-review, human-review and PostgreSQL examples. `01-state-snapshots/`, `02-memory-saver/00_simple_counter.py` and `04-resume-after-failure/` need no key. `06-postgres-saver/` also needs PostgreSQL and `DB_URI`; see [its README](06-postgres-saver/README.md).

| File | What it shows |
|---|---|
| [`01-state-snapshots/00_inside_a_checkpoint.py`](01-state-snapshots/00_inside_a_checkpoint.py) | Look inside the checkpoints of one short run. |
| [`01-state-snapshots/01_time_travel.py`](01-state-snapshots/01_time_travel.py) | Replay and fork a run from an earlier checkpoint (Appendix G). |
| [`02-memory-saver/00_simple_counter.py`](02-memory-saver/00_simple_counter.py) | The same one-node counter without and with a checkpointer. |
| [`02-memory-saver/01_no_memory.py`](02-memory-saver/01_no_memory.py) | A chatbot compiled without a checkpointer forgets between runs. |
| [`02-memory-saver/02_memory_saver.py`](02-memory-saver/02_memory_saver.py) | The same chatbot with a MemorySaver and a thread_id remembers. |
| [`02-memory-saver/03_manual_history.py`](02-memory-saver/03_manual_history.py) | Memory without a checkpointer, where the caller carries the history. |
| [`02-memory-saver/04_three_pieces.py`](02-memory-saver/04_three_pieces.py) | The three pieces of persistence. |
| [`02-memory-saver/05_two_threads.py`](02-memory-saver/05_two_threads.py) | Reuse a thread to continue it; change it to isolate. |
| [`03-checkpoint-history/00_document_review_loop.py`](03-checkpoint-history/00_document_review_loop.py) | A checkpointed review loop and its checkpoint history. |
| [`04-resume-after-failure/00_resume_after_failure.py`](04-resume-after-failure/00_resume_after_failure.py) | A crashed run resumes from its last checkpoint. |
| [`05-run-until-interrupt/00_run_until_interrupt.py`](05-run-until-interrupt/00_run_until_interrupt.py) | Pause before a node, inspect, resume. |
| [`05-human-review-approval/00_human_review_approval.py`](05-human-review-approval/00_human_review_approval.py) | A human approval gate with interrupt_before and update_state. |
| [`05-dynamic-interrupt/00_interrupt_inside_node.py`](05-dynamic-interrupt/00_interrupt_inside_node.py) | Pause inside a node with interrupt(), resume with Command(resume=...). |

Run any of them from the repository root, for example:

```bash
python "7-Checkpointing/01-state-snapshots/00_inside_a_checkpoint.py"
```

Some scripts pause and ask you to type an answer in the terminal. `diagrams/` and `03-checkpoint-history/graph.png` are graph pictures saved by the scripts.

# Exercise solutions for Chapter 12

Solutions to the exercises of Chapter 12, *A Chatbot That Remembers You*. The chapter's application lives in [`9-LTM_chat/`](../../9-LTM_chat/README.md); these scripts import its `ltm_chat` package, so install that folder's requirements first:

```bash
pip install -r 9-LTM_chat/requirements.txt
```

Run every script from the repository root, for example:

```bash
python Exercise-Solutions/12-ltm-chat/ex2_two_users.py
```

None of them needs an API key. They drive the real graph with scripted models (`scripted.py`, the same fake as `9-LTM_chat/check_memory_crosses_threads.py`, extended so it can also stream) and keep both memories in RAM, so nothing touches `9-LTM_chat/data/`. Exercise 12.1 switches to the real models when `OPENAI_API_KEY` is set, because a real rewrite is the thing that exercise asks you to look at.

| Exercise | File | What it shows |
|---|---|---|
| 12.1 | `ex1_contradict_yourself.py` | Every saved profile version, with the lines each rewrite kept, added and dropped |
| 12.2 | `ex2_two_users.py` | Two users, separate namespaces; Sam's prompt carries Sam's profile and nothing of Lina's |

## Extra exercises

The final Chapter 12 keeps two exercises. These scripts answer exercises that were cut from the printed chapter; they still run and are kept here for readers who want more. The "break it on purpose" ones build the broken version inside the script, so the chapter's own files stay as they are.

| File | What it shows |
|---|---|
| `extra_break_injection.py` | `store` renamed to `memory_store`: the `TypeError`, then the real graph working |
| `extra_break_guard.py` | The `NO_UPDATE` guard deleted: the profile becomes `'NO_UPDATE'`, the history still has the facts |
| `extra_streaming_filter.py` | Without the `langgraph_node` test, the memory model's profile streams into the reply |
| `extra_profile_time_limit.py` | A time limit on the profile, as a read helper and as the SQLite store's own TTL |
| `extra_conversation_summaries.py` | A `("summaries", user_id)` namespace, a `summarize` node, and a new conversation that reads it |

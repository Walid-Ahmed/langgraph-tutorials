# Long-term memory and memory types

Code for Chapters 10 and 11 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY` in the root `.env` (`00_store_basics.py` needs none). `03-postgres-store/` also needs PostgreSQL and `DB_URI`; see [its README](03-postgres-store/README.md).

| File | What it shows |
|---|---|
| [`00_store_basics.py`](00_store_basics.py) | The whole Store API with no model and no graph. |
| [`01_simple_cross_thread_memory.py`](01_simple_cross_thread_memory.py) | A checkpointer and a Store in one graph. |
| [`02_structured_cross_thread_memory.py`](02_structured_cross_thread_memory.py) | Writing memory back safely, as a structured profile. |
| [`04_semantic_memory_tools.py`](04_semantic_memory_tools.py) | A study assistant with semantic memory over an embedding-indexed InMemoryStore. |
| [`05_episodic_memory.py`](05_episodic_memory.py) | Episodic memory: past worked examples guide new answers. |
| [`06_procedural_memory.py`](06_procedural_memory.py) | Procedural memory: the assistant's instructions kept in the Store. |
| [`07-skills/01_review_without_skill.py`](07-skills/01_review_without_skill.py) | A paper review with no skill file. |
| [`07-skills/02_review_with_skill.py`](07-skills/02_review_with_skill.py) | The same review with its method loaded from a SKILL.md file. |
| [`07-skills/03_agent_loads_skill.py`](07-skills/03_agent_loads_skill.py) | An agent that picks a skill from a small library and loads it. |

Run any of them from the repository root, for example:

```bash
python "8-Long-Term-Memory/00_store_basics.py"
```

`07-skills/skills/` holds the skill files the last three scripts read. `diagrams/` holds graph pictures saved by the scripts.

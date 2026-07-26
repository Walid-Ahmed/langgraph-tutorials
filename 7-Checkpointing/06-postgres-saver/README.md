# Durable checkpoints with PostgresSaver

Code for Chapter 9 of *Building AI Agents with LangGraph*: one process saves a chat turn in PostgreSQL and exits, a new process recalls it.

**Needs:** `OPENAI_API_KEY` and `DB_URI` in the root `.env`, and a running PostgreSQL server. If you don't have one yet, follow [`13-Postgres-Setup/`](../../13-Postgres-Setup/README.md) (Appendix F) first.

| File | What it does |
|---|---|
| [`00_setup_tables.py`](00_setup_tables.py) | Creates PostgresSaver's checkpoint tables, once. |
| [`01_save_name.py`](01_save_name.py) | Saves one turn in PostgreSQL, then the process exits. |
| [`02_recall_name.py`](02_recall_name.py) | A new process recalls the saved thread. |
| [`run_demo.sh`](run_demo.sh) | Runs all three in order, after checking `.venv` and the database. |

From the repository root:

```bash
python "7-Checkpointing/06-postgres-saver/00_setup_tables.py"
python "7-Checkpointing/06-postgres-saver/01_save_name.py"
python "7-Checkpointing/06-postgres-saver/02_recall_name.py"
# or all three at once:
"7-Checkpointing/06-postgres-saver/run_demo.sh"     # chmod +x it first if needed
```

The second script should still know the name you gave in the first. To look at the tables in pgAdmin, see [`pgadmin_view_tables.md`](pgadmin_view_tables.md).

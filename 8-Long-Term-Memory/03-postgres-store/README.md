# Durable long-term memory with PostgresStore

Code for Chapter 10 of *Building AI Agents with LangGraph*: one process saves a user profile in PostgreSQL and exits, a new process reads it back.

**Needs:** `DB_URI` in the root `.env` and a running PostgreSQL server. If you don't have one yet, follow [`13-Postgres-Setup/`](../../13-Postgres-Setup/README.md) (Appendix F) first.

| File | What it does |
|---|---|
| [`00_setup_tables.py`](00_setup_tables.py) | Creates PostgresStore's tables, once. |
| [`01_save_profile.py`](01_save_profile.py) | Saves one profile, then exits. |
| [`02_read_profile.py`](02_read_profile.py) | A fresh process reads the profile back. |
| [`run_demo.sh`](run_demo.sh) | Runs all three in order. |

From the repository root:

```bash
python "8-Long-Term-Memory/03-postgres-store/00_setup_tables.py"
python "8-Long-Term-Memory/03-postgres-store/01_save_profile.py"
python "8-Long-Term-Memory/03-postgres-store/02_read_profile.py"
```

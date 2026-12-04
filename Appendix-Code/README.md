# Appendix code

The runnable programs printed in the book's appendices. Run every one from the repository root.

| Folder | Appendix | Files | API key? |
|---|---|---|---|
| [`A-setup/`](A-setup/) | A. Environment Setup | `check_setup.py` (Listing A.1) | No |
| [`C-quick-reference/`](C-quick-reference/) | C. LangGraph Quick Reference | `one_page_refresher.py` (Listing C.1) | No |
| [`D-pydantic/`](D-pydantic/) | D. Pydantic Cheat-Sheet | `01_models.py`, `02_validators.py`, `03_structured_output.py`, `04_pydantic_state.py` (Listings D.1-D.4) | Only `03` |
| [`E-fastapi/`](E-fastapi/) | E. FastAPI Cheat-Sheet | `hello_api.py`, `weather_api.py`, `graph_api.py` (Listings E.1-E.3) | No |

Appendix E needs two extra packages: `pip install -r "Appendix-Code/E-fastapi/requirements.txt"`.
Appendix F's code is in [`13-Postgres-Setup/`](../13-Postgres-Setup/), and Appendix G's in `7-Checkpointing/01-state-snapshots/01_time_travel.py`.

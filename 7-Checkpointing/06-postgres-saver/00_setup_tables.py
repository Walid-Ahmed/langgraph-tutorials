# 00_setup_tables.py: create PostgresSaver's checkpoint tables, once (Chapter 9, section 9.10).
# Needs a running PostgreSQL database and DB_URI in .env (Appendix F). Run from the repository root:
#   python "7-Checkpointing/06-postgres-saver/00_setup_tables.py"
# Then run 01_save_name.py and 02_recall_name.py as two separate commands.

import os

from dotenv import load_dotenv
from langgraph.checkpoint.postgres import PostgresSaver

load_dotenv()
DB_URI = os.getenv("DB_URI")   # postgresql://…@localhost:5432/langgraph_stm?sslmode=disable

with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
    checkpointer.setup()       # creates LangGraph's checkpoint tables

print("PostgresSaver checkpoint tables are ready.")

# 01_save_profile.py: save one profile in PostgresStore, then exit (Chapter 10, section 10.5).
# Run 00_setup_tables.py once first, then this script, then 02_read_profile.py as a separate command.
# Needs a PostgreSQL database and DB_URI in .env (Appendix F). Run from the repository root:
#   python "8-Long-Term-Memory/03-postgres-store/01_save_profile.py"

import os

from dotenv import load_dotenv
from langgraph.store.postgres import PostgresStore

load_dotenv()
DB_URI = os.getenv("DB_URI")
NAMESPACE = ("user-1", "memories")

profile = {"name": "Walid", "role": "Engineering manager",
           "preferences": ["concise explanations"]}

with PostgresStore.from_conn_string(DB_URI) as store:
    store.put(NAMESPACE, "user_details", profile)
print("Saved:", profile)
# the process ends here: the profile now lives only in PostgreSQL

# 02_read_profile.py: a fresh process reads the profile back from PostgresStore (Chapter 10, section 10.5).
# Run it after 01_save_profile.py has finished; nothing but the database connects the two.
# Needs a PostgreSQL database and DB_URI in .env (Appendix F). Run from the repository root:
#   python "8-Long-Term-Memory/03-postgres-store/02_read_profile.py"

import os

from dotenv import load_dotenv
from langgraph.store.postgres import PostgresStore

load_dotenv()
DB_URI = os.getenv("DB_URI")
NAMESPACE = ("user-1", "memories")

with PostgresStore.from_conn_string(DB_URI) as store:
    item = store.get(NAMESPACE, "user_details")
print("Loaded:", item.value)     # reloaded from PostgreSQL, not from RAM

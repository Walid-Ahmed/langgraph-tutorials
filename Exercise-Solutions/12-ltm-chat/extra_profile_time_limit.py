# extra_profile_time_limit.py: Extra exercise (cut from the printed Chapter 12), drop a profile older than a set age on the next read.
# Part 1 is the helper version (the change to memory.get_profile); part 2 is the Store's own TTL, on SQLite.
# No API key and no model: it only reads and writes the store. Part 2 sleeps 3 seconds. Run from the repo root:
#   python Exercise-Solutions/12-ltm-chat/extra_profile_time_limit.py

import scripted  # noqa: F401  first: puts 9-LTM_chat/ on the import path

import sqlite3  # noqa: E402
import time  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402

from langgraph.store.base import BaseStore  # noqa: E402
from langgraph.store.memory import InMemoryStore  # noqa: E402
from langgraph.store.sqlite import SqliteStore  # noqa: E402

from ltm_chat import memory  # noqa: E402

MAX_PROFILE_AGE = timedelta(days=30)


def get_fresh_profile(
    store: BaseStore, user_id: str, now: datetime | None = None
) -> memory.Profile | None:
    """memory.get_profile with a time limit: an old profile is deleted on this read."""
    profile = memory.get_profile(store, user_id)
    if profile is None:
        return None
    now = now or datetime.now(timezone.utc)
    saved_at = profile.saved_at
    if saved_at.tzinfo is None:   # SqliteStore returns UTC times with no time zone
        saved_at = saved_at.replace(tzinfo=timezone.utc)
    if now - saved_at > MAX_PROFILE_AGE:
        # clear_profile deletes the profile AND its history: the history holds the same
        # facts, so they expire together (the run prints "history left : []").
        memory.clear_profile(store, user_id)
        return None
    return profile


PROFILE = "- Name: Sam\n- Project: TaskManager"
user_id = "sam"

print("Part 1: the helper, on both of the app's backends")
today = datetime.now(timezone.utc)
next_month = today + timedelta(days=31)   # a pretend clock, so nobody waits a month

sqlite_conn = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
sqlite_store = SqliteStore(sqlite_conn)
sqlite_store.setup()

for name, store in [("InMemoryStore", InMemoryStore()), ("SqliteStore", sqlite_store)]:
    memory.save_profile(store, user_id, PROFILE)
    profile_today = get_fresh_profile(store, user_id, now=today)
    profile_later = get_fresh_profile(store, user_id, now=next_month)
    print(f"  {name}")
    print("    read today         :", repr(profile_today.text))
    print("    read 31 days later :", profile_later)
    print("    history left       :", memory.get_history(store, user_id))
sqlite_conn.close()

print("\nPart 2: the Store's own TTL (SQLite)")
conn = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
# default_ttl is in minutes: 0.02 is 1.2 seconds. Reads don't restart the clock.
ttl_store = SqliteStore(conn, ttl={"default_ttl": 0.02, "refresh_on_read": False})
ttl_store.setup()
memory.save_profile(ttl_store, user_id, PROFILE)
time.sleep(3)   # the sweep compares whole seconds, so leave a margin

print("  after 3 s, before a sweep:", repr(memory.get_profile_text(ttl_store, user_id)))
removed = ttl_store.sweep_ttl()
print(f"  sweep_ttl() removed {removed} items")
print("  after the sweep          :", memory.get_profile_text(ttl_store, user_id))
conn.close()

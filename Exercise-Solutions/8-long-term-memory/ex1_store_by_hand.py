# ex1_store_by_hand.py: the whole Store API in a dozen lines (Chapter 10, Exercise 10.1; Appendix B, Listing B.25).
# put, get and search on an InMemoryStore; a second put on the same key is an update.
# No API key needed. Run from the repository root:
#   python "Exercise-Solutions/8-long-term-memory/ex1_store_by_hand.py"
#
# Expected output:
#   {'name': 'Walid', 'role': 'ML engineer'}
#   ['profile', 'learning_goal']
#   Senior ML engineer True

import time
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
ns = ("you", "memories")

store.put(ns, "profile", {"name": "Walid", "role": "ML engineer"})
store.put(ns, "learning_goal", {"goal": "ship a LangGraph agent"})

print(store.get(ns, "profile").value)
print([item.key for item in store.search(ns)])

time.sleep(1)
store.put(ns, "profile", {"name": "Walid", "role": "Senior ML engineer"})
item = store.get(ns, "profile")
print(item.value["role"], item.created_at < item.updated_at)

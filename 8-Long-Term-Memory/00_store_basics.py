# 00_store_basics.py: the whole Store API with no model and no graph (Chapter 10, section 10.2).
# put, get and search on one namespace, then a second put with the same key updates the entry.
# No API key needed. Run from the repository root:
#   python "8-Long-Term-Memory/00_store_basics.py"

from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
namespace = ("walid", "memories")          # (user_id, "memories") keeps users isolated

# put(namespace, key, value): create or update one memory
store.put(namespace, "profile", {"name": "Walid", "role": "software engineer",
                                 "preference": "concise explanations"})
store.put(namespace, "learning_goal", {"topic": "LangGraph long-term memory"})

# get(namespace, key): fetch one exact memory (returns None if absent)
profile = store.get(namespace, "profile")
print(profile.value)

# search(namespace): list the namespace (at most 10 items unless you pass limit=)
for item in store.search(namespace):
    print(f"- {item.key}: {item.value}")

# reusing the same namespace + key UPDATES the entry
store.put(namespace, "profile", {"name": "Walid", "role": "software engineer",
                                 "preference": "step-by-step explanations"})
updated = store.get(namespace, "profile")
print(updated.value)

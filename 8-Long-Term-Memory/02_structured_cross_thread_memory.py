# 02_structured_cross_thread_memory.py: write memory back safely (Chapter 10, section 10.4).
# Structured extraction from the latest human message, merged into the profile; a guest user sees nothing.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "8-Long-Term-Memory/02_structured_cross_thread_memory.py"

import json
from dataclasses import dataclass

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from pydantic import BaseModel, Field

load_dotenv()
model = ChatOpenAI(model="gpt-4o-mini", temperature=0)


@dataclass
class Context:
    user_id: str


class MemoryUpdate(BaseModel):
    """New facts explicitly stated by the user in the latest message."""
    name: str | None = None                             # a string, or None when not mentioned
    role: str | None = None
    preferences: list[str] = Field(default_factory=list)  # a fresh empty list for each update
    goals: list[str] = Field(default_factory=list)


def chat(state: MessagesState, runtime: Runtime[Context]) -> dict:
    saved = runtime.store.get((runtime.context.user_id, "memories"), "profile")
    profile = json.dumps(saved.value) if saved else "No saved profile for this user."
    system = SystemMessage("You are a helpful assistant. Use the saved user profile when "
                           f"relevant, but do not invent missing facts.\n\nProfile:\n{profile}")
    return {"messages": [model.invoke([system, *state["messages"]])]}


def update_memory(state: MessagesState, runtime: Runtime[Context]) -> dict:
    namespace = (runtime.context.user_id, "memories")
    existing_item = runtime.store.get(namespace, "profile")
    existing = dict(existing_item.value) if existing_item else {}

    # Only the latest HUMAN message, never the assistant's own words.
    latest = next(m for m in reversed(state["messages"]) if isinstance(m, HumanMessage))
    update = model.with_structured_output(MemoryUpdate).invoke([
        SystemMessage("Extract only personal facts the user explicitly states. "
                      "Do not infer from questions or the assistant response. "
                      "Return empty fields when there is nothing new."),
        latest,
    ])

    merged = dict(existing)                       # start from what we already know
    if update.name: merged["name"] = update.name
    if update.role: merged["role"] = update.role
    for field in ("preferences", "goals"):        # union, de-duplicated, order-preserving
        # getattr(update, field) reads update.preferences or update.goals by name;
        # dict.fromkeys(...) drops repeats but keeps the first-seen order.
        combined = list(dict.fromkeys([*merged.get(field, []), *getattr(update, field)]))
        if combined: merged[field] = combined

    if merged != existing:
        runtime.store.put(namespace, "profile", merged)   # newest explicit value wins
    return {}


builder = StateGraph(MessagesState, context_schema=Context)
builder.add_node("chat", chat)
builder.add_node("update_memory", update_memory)
builder.add_edge(START, "chat")
builder.add_edge("chat", "update_memory")
builder.add_edge("update_memory", END)
store = InMemoryStore()
graph = builder.compile(checkpointer=MemorySaver(), store=store)

runs = [
    ("walid", "walid-chat-1", "Hi, I'm Walid, a software engineer. I prefer concise answers."),
    ("walid", "walid-chat-2", "New chat. I'm now an engineering manager. What do you remember?"),
    ("guest", "guest-chat-1", "What do you remember about me?"),
]
for user_id, thread_id, text in runs:
    config = {"configurable": {"thread_id": thread_id}}
    user_input = {"messages": [{"role": "user", "content": text}]}
    result = graph.invoke(user_input, config, context=Context(user_id=user_id))
    profile = store.get((user_id, "memories"), "profile")
    print(f"[{thread_id}] Assistant: {result['messages'][-1].content}")
    print(f"[{thread_id}] Saved profile: {profile.value if profile else None}\n")

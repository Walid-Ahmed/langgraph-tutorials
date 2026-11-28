# 01_simple_cross_thread_memory.py: a checkpointer and a Store in one graph (Chapter 10, section 10.3).
# Two threads for the same user: the second is a new conversation but reads the profile the first one saved.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "8-Long-Term-Memory/01_simple_cross_thread_memory.py"

from dataclasses import dataclass

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

load_dotenv()
model = ChatOpenAI(model="gpt-4o-mini", temperature=0)


@dataclass                # a small class that only holds fields; Python writes __init__ for us
class Context:
    user_id: str          # identifies a PERSON, not a conversation


# Runtime[Context]: the runtime LangGraph passes in, carrying our Context and the Store.
def chat(state: MessagesState, runtime: Runtime[Context]) -> dict:
    namespace = (runtime.context.user_id, "memories")    # this user's folder
    saved = runtime.store.get(namespace, "user_details")
    # One-line if/else: the saved text if there is an item, otherwise a placeholder.
    profile = saved.value["memory"] if saved else "No existing user details found."

    system = SystemMessage(
        f"You are a helpful assistant with memory. Personalize your answer only "
        f"with facts found in the saved user details.\n\nSaved user details:\n{profile}"
    )
    response = model.invoke([system, *state["messages"]])
    return {"messages": [response]}


def update_memory(state: MessagesState, runtime: Runtime[Context]) -> dict:
    namespace = (runtime.context.user_id, "memories")
    saved = runtime.store.get(namespace, "user_details")
    profile = saved.value["memory"] if saved else "No existing user details found."

    # The newest HumanMessage: walk the list backwards and take the first match.
    latest = next(m for m in reversed(state["messages"]) if isinstance(m, HumanMessage))
    prompt = SystemMessage(
        f"Maintain a concise bulleted user profile.\n\nCURRENT PROFILE:\n{profile}\n\n"
        "Keep existing facts, add or update only facts the user explicitly states in "
        "the latest message, and return the complete updated profile."
    )
    updated = model.invoke([prompt, latest])
    runtime.store.put(namespace, "user_details", {"memory": updated.content})
    return {}


builder = StateGraph(MessagesState, context_schema=Context)
builder.add_node("chat", chat)
builder.add_node("update_memory", update_memory)
builder.add_edge(START, "chat")
builder.add_edge("chat", "update_memory")
builder.add_edge("update_memory", END)

graph = builder.compile(
    checkpointer=MemorySaver(),   # short-term: message history per thread_id
    store=InMemoryStore(),        # long-term: user facts per namespace
)

# Identity has two jobs, so it travels through two channels:
context = Context(user_id="walid")                          # picks the user's memory
for thread_id, text in [
    ("walid-chat-1", "My name is Walid. I'm a software engineer."),
    ("walid-chat-2", "This is a new chat. What do you remember about me?"),
]:
    config = {"configurable": {"thread_id": thread_id}}     # picks the conversation
    user_input = {"messages": [{"role": "user", "content": text}]}
    result = graph.invoke(user_input, config, context=context)
    print(f"[{thread_id}] User: {text}")
    print(f"[{thread_id}] Assistant: {result['messages'][-1].content}\n")

# extra_break_injection.py: Extra exercise (cut from the printed Chapter 12), rename the chat node's `store` parameter and watch LangGraph stop filling it in.
# Builds the graph of Listing 12.1 with that one rename, runs a turn and prints the TypeError, then runs the real graph.
# No API key: scripted models, everything in RAM. Run from the repo root:
#   python Exercise-Solutions/12-ltm-chat/extra_break_injection.py

from scripted import ScriptedModel  # first: puts 9-LTM_chat/ on the import path

from langchain_core.messages import HumanMessage, SystemMessage  # noqa: E402
from langchain_core.runnables import RunnableConfig  # noqa: E402
from langgraph.checkpoint.memory import MemorySaver  # noqa: E402
from langgraph.graph import END, START, StateGraph  # noqa: E402
from langgraph.store.base import BaseStore  # noqa: E402
from langgraph.store.memory import InMemoryStore  # noqa: E402

from ltm_chat import memory  # noqa: E402
from ltm_chat.graph import (  # noqa: E402
    ChatState,
    build_graph,
    get_user_id,
    make_update_memory_node,
)
from ltm_chat.prompts import chat_prompt  # noqa: E402


def make_chat_node(model):
    """graph.py's make_chat_node, with `store` renamed to `memory_store`."""

    def chat(state: ChatState, config: RunnableConfig, memory_store: BaseStore):
        profile = memory.get_profile_text(memory_store, get_user_id(config))
        system = SystemMessage(content=chat_prompt(profile))
        reply = model.invoke([system, *state["messages"]])
        return {"messages": [reply]}

    return chat


chat_model = ScriptedModel(replies=["Hi Evgeny!"])
memory_model = ScriptedModel(replies=["NO_UPDATE"])

builder = StateGraph(ChatState)
builder.add_node("chat", make_chat_node(chat_model))
builder.add_node("update_memory", make_update_memory_node(memory_model))
builder.add_edge(START, "chat")
builder.add_edge("chat", "update_memory")
builder.add_edge("update_memory", END)
broken_graph = builder.compile(checkpointer=MemorySaver(), store=InMemoryStore())

config = {"configurable": {"thread_id": "t1", "user_id": "1"}}
initial_state = {"messages": [HumanMessage(content="Hi, I'm Evgeny.")]}

try:
    result = broken_graph.invoke(initial_state, config)
except TypeError as error:
    print("Broken graph:", type(error).__name__, "-", error)

# The real graph.py, same input: `store` is a name LangGraph knows, so it is filled in.
fixed_graph = build_graph(
    chat_model, memory_model, checkpointer=MemorySaver(), store=InMemoryStore()
)
result = fixed_graph.invoke(initial_state, config)
print("Fixed graph: ", result["messages"][-1].content)

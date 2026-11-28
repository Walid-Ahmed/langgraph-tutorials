# Baseline "no memory" example: a graph compiled WITHOUT a checkpointer.
# Each graph.invoke() starts from a clean slate, so a second run has no idea
# what was said in the first — demonstrates why checkpointing is needed.
#
# Run from the repository root (requires OPENAI_API_KEY in the environment):
#   python "7-Checkpointing/02-memory-saver/01_no_memory.py"

import sys
from pathlib import Path
from typing import Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(REPO_ROOT))
from util import plot_graph

load_dotenv(REPO_ROOT / ".env")

llm = ChatOpenAI(model="gpt-4o", max_tokens=256)


class State(TypedDict):
    # `add_messages` is a reducer. During ONE graph invocation, it appends a
    # node's new message to the messages already present in the current state.
    #
    # Important: a reducer is not persistent memory. Without a checkpointer,
    # this accumulated state is discarded when graph.invoke() finishes.
    messages: Annotated[list, add_messages]


def chat_node(state: State):
    # ChatOpenAI takes LangChain message objects as they are, so the node can
    # pass the whole history straight to the model, as in every other chapter.
    reply = llm.invoke(state["messages"])

    # `add_messages` appends this AIMessage to the messages already in state.
    return {"messages": [reply]}


# Build a one-node graph:
# START -> chat -> END
builder = StateGraph(State)
builder.add_node("chat", chat_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)

# No checkpointer is passed to compile(). The graph can process messages, but
# it has nowhere to save state between separate invoke() calls.
graph = builder.compile()

plot_graph(graph)

# Run 1 — introduce yourself.
# The returned state contains both this user message and the assistant reply,
# but we deliberately do not save or pass that result into the next call.
graph.invoke({"messages": [{"role": "user", "content": "Hi, my name is Walid"}]})

# Run 2 — this is a completely fresh input state. Reusing the same `graph`
# Python object does NOT preserve the first run. Persistence requires either:
# 1. a checkpointer plus a thread_id, or
# 2. manually passing the previous message history into this invocation.
result = graph.invoke({"messages": [{"role": "user", "content": "What is my name?"}]})
print("Bot:", result["messages"][-1].content)

# Expected meaning: the model cannot know the name from Run 1 because it did
# not receive Run 1's messages. Exact wording can vary between model calls.
# Example: "I don't know your name; you haven't told me."

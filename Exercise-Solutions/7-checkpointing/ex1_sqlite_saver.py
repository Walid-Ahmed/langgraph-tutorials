# ex1_sqlite_saver.py: the chatbot with a file-backed checkpointer that survives a restart (Chapter 9, Exercise 9.4; Appendix B, Listing B.21).
# Run it twice. The first run introduces you; the second, a new process, asks your name
# and still gets it, because the checkpoint is in chat_memory.db, not in memory.
# Delete chat_memory.db to start over.
# Needs OPENAI_API_KEY in .env and `pip install langgraph-checkpoint-sqlite`. Run from the repository root:
#   python "Exercise-Solutions/7-checkpointing/ex1_sqlite_saver.py" "Hi, my name is Walid"
#   python "Exercise-Solutions/7-checkpointing/ex1_sqlite_saver.py" "What is my name?"

import sys
from typing import Annotated

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

load_dotenv()
QUESTION = sys.argv[1] if len(sys.argv) > 1 else "What is my name?"


class State(TypedDict):
    messages: Annotated[list, add_messages]


llm = ChatOpenAI(model="gpt-4o", max_tokens=256)


def chat_node(state: State):
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(State)
builder.add_node("chat", chat_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)

with SqliteSaver.from_conn_string("chat_memory.db") as checkpointer:
    graph = builder.compile(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": "walid-session"}}
    initial_state = {"messages": [{"role": "user", "content": QUESTION}]}
    result = graph.invoke(initial_state, config)
    print("Bot:", result["messages"][-1].content)

# 01_save_name.py: one turn saved in PostgreSQL, then the process exits (Chapter 9, section 9.10).
# Section 9.4's chatbot with a PostgresSaver; the thread_id is the only link between the two scripts.
# Needs OPENAI_API_KEY and DB_URI in .env, and the tables from 00_setup_tables.py. Run from the repository root:
#   python "7-Checkpointing/06-postgres-saver/01_save_name.py"

import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, MessagesState, StateGraph

load_dotenv()
DB_URI = os.getenv("DB_URI")
llm = ChatOpenAI(model="gpt-4o")
THREAD_ID = "chat_session_walid"          # the only link to the next script


def chatbot(state: MessagesState) -> dict:
    return {"messages": [llm.invoke(state["messages"])]}


def build_graph(checkpointer: PostgresSaver):
    builder = StateGraph(MessagesState)
    builder.add_node("chatbot", chatbot)
    builder.add_edge(START, "chatbot")
    builder.add_edge("chatbot", END)
    return builder.compile(checkpointer=checkpointer)


with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
    graph = build_graph(checkpointer)
    config = {"configurable": {"thread_id": THREAD_ID}}

    message = "Hi! My name is Walid."
    user_input = {"messages": [HumanMessage(message)]}
    result = graph.invoke(user_input, config=config)
    print(f"User: {message}")
    print(f"AI: {result['messages'][-1].content}")
# the process ends here: every Python object above is destroyed

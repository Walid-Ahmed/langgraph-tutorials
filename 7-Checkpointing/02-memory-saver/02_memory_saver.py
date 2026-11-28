# 02_memory_saver.py: the same chatbot with a MemorySaver and a thread_id remembers (Chapter 9, section 9.4).
# Three lines differ from 01_no_memory.py: the saver, compile(checkpointer=...), and the config.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/02_memory_saver.py"

from typing import Annotated

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

load_dotenv()


class State(TypedDict):
    messages: Annotated[list, add_messages]


llm = ChatOpenAI(model="gpt-4o", max_tokens=256)


def chat_node(state: State):
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(State)
builder.add_node("chat", chat_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)

checkpointer = MemorySaver()                               # 1. a place to save
graph = builder.compile(checkpointer=checkpointer)         # 2. attach it at compile
config = {"configurable": {"thread_id": "walid-session"}}  # 3. one conversation

first_input = {"messages": [{"role": "user", "content": "Hi, my name is Walid"}]}
graph.invoke(first_input, config)

second_input = {"messages": [{"role": "user", "content": "What is my name?"}]}
result = graph.invoke(second_input, config)
print("Bot:", result["messages"][-1].content)

saved = graph.get_state(config)          # peek at the latest checkpoint
print("Next nodes:", saved.next)         # () because the graph reached END

# 02_memory_saver.py: the same chatbot with a MemorySaver and a thread_id remembers (Chapter 9, section 9.3).
# Three lines differ from 01_no_memory.py: the saver, compile(checkpointer=...), and the config.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/02_memory_saver.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

load_dotenv()

llm = ChatOpenAI(model="gpt-4o", max_tokens=256)


def chat_node(state: MessagesState):    # MessagesState = messages + add_messages, as in Chapter 3
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("chat", chat_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)

checkpointer = MemorySaver()                               # 1. a place to save
graph = builder.compile(checkpointer=checkpointer)         # 2. attach it at compile
config = {"configurable": {"thread_id": "walid-session"}}  # 3. one conversation

first_input = {"messages": [HumanMessage(content="Hi, my name is Walid")]}
graph.invoke(first_input, config)

second_input = {"messages": [HumanMessage(content="What is my name?")]}
result = graph.invoke(second_input, config)
print("Bot:", result["messages"][-1].content)

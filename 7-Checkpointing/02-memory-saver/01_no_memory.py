# 01_no_memory.py: a chatbot compiled without a checkpointer forgets between runs (Chapter 9, section 9.3).
# Two invokes on the same graph; the second has no idea what the first was told.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/01_no_memory.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph

load_dotenv()

llm = ChatOpenAI(model="gpt-4o", max_tokens=256)


def chat_node(state: MessagesState):    # MessagesState = messages + add_messages, as in Chapter 3
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("chat", chat_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
graph = builder.compile()                       # <-- no checkpointer

first_input = {"messages": [HumanMessage(content="Hi, my name is Walid")]}
graph.invoke(first_input)

second_input = {"messages": [HumanMessage(content="What is my name?")]}
result = graph.invoke(second_input)
print("Bot:", result["messages"][-1].content)

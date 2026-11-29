# 03_manual_history.py: memory without a checkpointer, where the caller carries the history.
# Companion to Chapter 9, section 9.3 (not printed there; Listing 3.5 shows the same pattern).
# Each turn resends the whole returned message list plus the new question.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/03_manual_history.py"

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
first_result = graph.invoke(first_input)
conversation_history = first_result["messages"]            # the CALLER stores it

second_question = HumanMessage(content="What is my name?")
second_input = {"messages": conversation_history + [second_question]}
second_result = graph.invoke(second_input)                 # resend the WHOLE history
print("Bot:", second_result["messages"][-1].content)

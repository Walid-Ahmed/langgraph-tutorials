# 03_manual_history.py: memory without a checkpointer, where the caller carries the history (Chapter 9, section 9.4).
# Each turn resends the whole returned message list plus the new question.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/03_manual_history.py"

from typing import Annotated

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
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
graph = builder.compile()                       # <-- no checkpointer

first_input = {"messages": [{"role": "user", "content": "Hi, my name is Walid"}]}
first_result = graph.invoke(first_input)
conversation_history = first_result["messages"]            # the CALLER stores it

second_input = {"messages": conversation_history
                + [{"role": "user", "content": "What is my name?"}]}
second_result = graph.invoke(second_input)                 # resend the WHOLE history
print("Bot:", second_result["messages"][-1].content)

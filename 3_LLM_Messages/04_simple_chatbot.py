# 04_simple_chatbot.py: a one-node chatbot (Chapter 3, Listing 3.5).
# The node sends the whole message history to the model and returns only the reply.
# Needs OPENAI_API_KEY in a .env file. Run from the repository root:
#   python "3_LLM_Messages/04_simple_chatbot.py"

from typing import Annotated
from typing_extensions import TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

load_dotenv()                                    # reads OPENAI_API_KEY from .env
llm = ChatOpenAI(model="gpt-4o", temperature=0)  # built once, reused by every call


class ChatState(TypedDict):
    messages: Annotated[list, add_messages]      # append, don't replace


def chatbot_node(state: ChatState) -> dict:
    response = llm.invoke(state["messages"])     # send the WHOLE conversation
    return {"messages": [response]}              # return ONLY the new reply


graph = StateGraph(ChatState)
graph.add_node("chatbot", chatbot_node)
graph.add_edge(START, "chatbot")
graph.add_edge("chatbot", END)
app = graph.compile()

initial_state = {"messages": [HumanMessage(content="What is RAG?")]}
final_state = app.invoke(initial_state)

for message in final_state["messages"]:
    print(f"{message.__class__.__name__}: {message.content}")

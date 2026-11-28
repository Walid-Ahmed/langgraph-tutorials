# 05_chatbot_messages_state.py: the Listing 3.4 chatbot on the built-in MessagesState (Chapter 3, Listing 3.5).
# Same graph, same node, same output; the hand-written ChatState class is gone.
# Needs OPENAI_API_KEY in a .env file. Run from the repository root:
#   python "3_LLM_Messages/05_chatbot_messages_state.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import MessagesState, StateGraph, START, END

load_dotenv()                                    # reads OPENAI_API_KEY from .env
llm = ChatOpenAI(model="gpt-4o", temperature=0)  # built once, reused by every call


def chatbot_node(state: MessagesState) -> dict:  # MessagesState already has messages + add_messages
    response = llm.invoke(state["messages"])     # send the WHOLE conversation
    return {"messages": [response]}              # return ONLY the new reply


graph = StateGraph(MessagesState)                # no schema class to write
graph.add_node("chatbot", chatbot_node)
graph.add_edge(START, "chatbot")
graph.add_edge("chatbot", END)
app = graph.compile()

initial_state = {"messages": [HumanMessage(content="What is RAG?")]}
final_state = app.invoke(initial_state)

for message in final_state["messages"]:
    print(f"{message.__class__.__name__}: {message.content}")

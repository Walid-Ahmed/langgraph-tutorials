# 05_chatbot_messages_state.py: the Listing 3.4 chatbot on MessagesState, run for two turns (Chapter 3, Listing 3.5).
# Same node and graph as Listing 3.4; the hand-written ChatState class is gone.
# Turn 2 passes turn 1's messages back in, so the model can answer with the name it heard.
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

# Turn 1: one message in.
first_state = {"messages": [HumanMessage(content="Hi, my name is Alex.")]}
first_result = app.invoke(first_state)
print(f"After turn 1: {len(first_result['messages'])} messages")

# Turn 2: pass turn 1's messages back in, plus the new question.
second_question = HumanMessage(content="What is my name?")
second_state = {"messages": first_result["messages"] + [second_question]}
second_result = app.invoke(second_state)
print(f"After turn 2: {len(second_result['messages'])} messages\n")

for message in second_result["messages"]:
    print(f"{message.__class__.__name__}: {message.content}")

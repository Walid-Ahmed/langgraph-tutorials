# 06_extend_messages_state.py: MessagesState plus your own fields (Chapter 3, Listing 3.6).
# A subclass keeps `messages` and add_messages, and adds turn_count and user_id beside it.
# No API key needed: a fixed greeting stands in for the model. Run from the repository root:
#   python "3_LLM_Messages/06_extend_messages_state.py"

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph


class MyGraphState(MessagesState):    # inherits messages + add_messages
    turn_count: int
    user_id: str


def greet(state: MyGraphState) -> dict:
    # A fixed reply stands in for the model, so the run needs no key.
    turn = state["turn_count"] + 1
    reply = AIMessage(f"Hello {state['user_id']}, this is turn {turn}.")
    return {"messages": [reply], "turn_count": turn}


builder = StateGraph(MyGraphState)
builder.add_node("greet", greet)
builder.add_edge(START, "greet")
builder.add_edge("greet", END)
app = builder.compile()

initial_state = {"messages": [HumanMessage("Hi!")], "turn_count": 0, "user_id": "maya"}
result = app.invoke(initial_state)

for message in result["messages"]:
    print(f"{message.type}: {message.content}")
print("turn_count:", result["turn_count"])
print("user_id:", result["user_id"])

# 03_messages_reducer.py: the add_messages reducer (Chapter 3, Listing 3.3).
# The node returns ONE new message; add_messages appends it to the history.
# No API key needed. Run from the repository root:
#   python "2-Reducer/03_messages_reducer.py"

from typing import Annotated
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages


class StateWithMessages(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]   # any message type


def node_messages_reducer(state: StateWithMessages) -> dict:
    print("Current Messages:", [m.content for m in state["messages"]])
    # Return ONE new message; add_messages appends it to the history.
    return {"messages": [HumanMessage(content="Hello from the node!")]}


graph = StateGraph(StateWithMessages)
graph.add_node("update_node", node_messages_reducer)
graph.add_edge(START, "update_node")
graph.add_edge("update_node", END)
app = graph.compile()

initial_state = {"messages": [HumanMessage(content="Initial message.")]}
final_state = app.invoke(initial_state)

contents = [m.content for m in final_state["messages"]]
print("Final messages:", contents)

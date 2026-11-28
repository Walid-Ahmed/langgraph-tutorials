# 00b_tool_call_ids.py: pairing tool results with requests by id (Chapter 6, Listing 6.9).
# A hand-written model reply asks for two tools; a ToolNode really runs them.
# No API key needed. Run from the repository root:
#   python "6-Agents/00b_tool_call_ids.py"

from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

DEVICE_LOG: list[str] = []


@tool
def turn_on_light(room: str) -> str:
    """Turn on the lights in one room of the house, e.g. 'kitchen'."""
    DEVICE_LOG.append(f"light on: {room}")
    return f"The {room} light is on."


@tool
def set_thermostat(temperature: float, unit: Literal["C", "F"] = "C") -> str:
    """Set the home thermostat to a target temperature in Celsius (C) or Fahrenheit (F)."""
    DEVICE_LOG.append(f"thermostat: {temperature}{unit}")
    return f"Thermostat set to {temperature}°{unit}."


builder = StateGraph(MessagesState)                 # a graph with one node that runs tools
builder.add_node("tools", ToolNode([turn_on_light, set_thermostat]))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
graph = builder.compile()

model_reply = AIMessage(content="", tool_calls=[    # the model's reply, written by hand
    {"name": "set_thermostat", "args": {"temperature": 22, "unit": "C"}, "id": "call_A"},
    {"name": "turn_on_light",  "args": {"room": "living room"},          "id": "call_B"},
])
initial_state = {"messages": [HumanMessage("I'm cold and it's dark in the living room"),
                              model_reply]}
result = graph.invoke(initial_state)
messages = result["messages"]

print("Messages after the tools node:")
for msg in messages:
    print(f"  {type(msg).__name__:12} tool_call_id={getattr(msg, 'tool_call_id', None)!s:7} "
          f"content={msg.content!r}")

# Index every request by its id, then look each result up by tool_call_id.
requests = {call["id"]: call
            for msg in messages if isinstance(msg, AIMessage)
            for call in msg.tool_calls}

print("\nEach result paired with the request it answers:")
for msg in messages:
    if isinstance(msg, ToolMessage):
        call = requests[msg.tool_call_id]
        print(f"  {msg.tool_call_id}: {call['name']}({call['args']}) -> {msg.content}")

print(f"\nDevice log: {DEVICE_LOG}  <- this time the tools really ran")

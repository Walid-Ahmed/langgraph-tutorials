# 00g_tool_errors.py: three kinds of tool trouble and who handles each (Chapter 6, Listing 6.9).
# A bad argument goes back to the model, a service outage is retried, "city not found" is an answer.
# No API key needed (the tool calls are written by hand); needs internet access.
# Run from the repository root:
#   python "6-Agents/00g_tool_errors.py"

import requests
from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import RetryPolicy

import weather_tools
from weather_tools import get_weather

builder = StateGraph(MessagesState)
builder.add_node("tools", ToolNode([get_weather]),
                 retry_policy=RetryPolicy(max_attempts=3, retry_on=requests.RequestException))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
graph = builder.compile()

calls = [   # three tool calls a model might send, written by hand
    ("1. Bad argument", {"name": "get_weather", "args": {"city": "Oslo", "units": "kelvin"}}),
    ("2. Service outage", {"name": "get_weather", "args": {"city": "Oslo"}}),
    ("3. Unknown city", {"name": "get_weather", "args": {"city": "Hogwarts"}}),
]

for title, call in calls:
    print(title)
    if title.startswith("2."):
        weather_tools.SIMULATE_OUTAGE["failures_left"] = 1    # the service fails once, then answers
    tool_call = {**call, "id": "call_1"}
    initial_state = {"messages": [AIMessage(content="", tool_calls=[tool_call])]}
    result = graph.invoke(initial_state)
    tool_message = result["messages"][-1]
    print(f"   status={tool_message.status!r}\n   content={tool_message.content!r}\n")

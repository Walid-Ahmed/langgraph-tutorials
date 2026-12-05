# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex6_3_break_the_schema.py"
#
# Exercise 6.3 — Break the schema on purpose (Appendix B)
#
# What it shows: the same bad argument (units="kelvin") gives an exception
# when YOU call the tool, and an error message when a ToolNode calls it for
# the model. No API key or internet needed: the check fails before any request.

import sys
from pathlib import Path

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "6-Agents"))
from weather_tools import get_weather  # noqa: E402

bad_args = {"city": "Oslo", "units": "kelvin"}

print("1. Calling the tool yourself:")
try:
    get_weather.invoke(bad_args)
except Exception as error:                          # you are the caller, so you get the exception
    print(f"   {type(error).__name__}: {str(error).splitlines()[2].strip()}")

print("2. Calling it through a ToolNode, as the model would:")
builder = StateGraph(MessagesState)
builder.add_node("tools", ToolNode([get_weather]))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
graph = builder.compile()

call = {"name": "get_weather", "args": bad_args, "id": "call_1"}
initial_state = {"messages": [AIMessage(content="", tool_calls=[call])]}
tool_message = graph.invoke(initial_state)["messages"][-1]
print(f"   ToolMessage status={tool_message.status!r}")
print(f"   content={tool_message.content!r}")

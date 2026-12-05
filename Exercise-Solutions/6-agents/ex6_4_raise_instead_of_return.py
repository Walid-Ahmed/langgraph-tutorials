# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex6_4_raise_instead_of_return.py"
#
# Exercise 6.4 — Raise instead of return (Appendix B)
#
# What it shows: a tool that RAISES on an unknown city stops the whole run,
# because ToolNode only turns bad-argument errors into messages and re-raises
# everything else. Returning a sentence (as weather_tools.py does) lets the
# model pass the news on. No API key needed (the tool call is written by hand);
# needs internet access for the city lookup.

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "6-Agents"))
from weather_tools import find_city  # noqa: E402


@tool
def get_local_time(city: str) -> str:
    """Get the current local time and weekday in a city, e.g. 'Tokyo'."""
    place = find_city(city)
    if place is None:
        raise ValueError("unknown city")              # was: return "No city called ... was found."
    now = datetime.now(ZoneInfo(place["timezone"]))
    return f"{place['name']}: {now.strftime('%A %H:%M')} local time"


builder = StateGraph(MessagesState)
builder.add_node("tools", ToolNode([get_local_time]))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
graph = builder.compile()

call = {"name": "get_local_time", "args": {"city": "Hogwarts"}, "id": "call_1"}   # written by hand
initial_state = {"messages": [AIMessage(content="", tool_calls=[call])]}
try:
    graph.invoke(initial_state)
    print("The model got a message.")
except ValueError as error:
    print(f"The run stopped with ValueError: {error}")

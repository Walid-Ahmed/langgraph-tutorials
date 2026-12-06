# graph.py: Chapter 2's Celsius graph, ready for LangGraph Server (Chapter 16, Listing 16.1).
# The same two nodes as "1-Langgraph basics/01_two_node_graph.py", but the file only builds
# and compiles the graph: the server imports it and runs it, so nothing here calls invoke().
# Start the server from this folder with: langgraph dev --no-browser

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class TempState(TypedDict):
    celsius: float       # the input
    scaled: float        # written by scale, read by shift
    fahrenheit: float    # the result


def scale(state: TempState) -> dict:
    return {"scaled": state["celsius"] * 9 / 5}


def shift(state: TempState) -> dict:
    return {"fahrenheit": state["scaled"] + 32}


builder = StateGraph(TempState)
builder.add_node("scale", scale)
builder.add_node("shift", shift)
builder.add_edge(START, "scale")
builder.add_edge("scale", "shift")
builder.add_edge("shift", END)
graph = builder.compile()   # the server looks for this name; langgraph.json points at it

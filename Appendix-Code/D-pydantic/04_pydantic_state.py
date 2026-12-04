# 04_pydantic_state.py: a Pydantic model as a graph's state (Appendix D, Listing D.4).
# Chapter 2's Celsius-to-Fahrenheit graph with a BaseModel state instead of a
# TypedDict: nodes read fields as attributes, and bad input is rejected before
# the first node runs.
# No API key needed. Run from the repository root:
#   python "Appendix-Code/D-pydantic/04_pydantic_state.py"

from pydantic import BaseModel, Field, ValidationError

from langgraph.graph import END, START, StateGraph


class TempState(BaseModel):
    celsius: float = Field(ge=-273.15)  # nothing is colder than absolute zero
    fahrenheit: float | None = None     # not set yet when the run starts


def convert(state: TempState) -> dict:
    # The node gets a TempState object, so it reads state.celsius, not state["celsius"].
    # It still returns a plain dict: only the fields it changes.
    return {"fahrenheit": state.celsius * 9 / 5 + 32}


builder = StateGraph(TempState)
builder.add_node("convert", convert)
builder.add_edge(START, "convert")
builder.add_edge("convert", END)
graph = builder.compile()

initial_state = {"celsius": 25}
result = graph.invoke(initial_state)
print("1. Result:", result)
print("   The result is a", type(result).__name__)

too_cold = {"celsius": -300}
try:
    graph.invoke(too_cold)
except ValidationError as error:
    print("2. Rejected before any node ran:", error.errors()[0]["msg"])

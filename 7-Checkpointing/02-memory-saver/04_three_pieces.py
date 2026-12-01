# 04_three_pieces.py: the three pieces of persistence (Chapter 9, Listing 9.1).
# A checkpointer, attached at compile, and a thread_id in config let a second
# invoke continue the first. No API key needed. Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/04_three_pieces.py"

from operator import add
from typing import Annotated

from typing_extensions import TypedDict
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver


class State(TypedDict):
    notes: Annotated[list[str], add]    # the reducer appends each invoke's notes
    summary: str


def count_notes(state: State) -> dict:
    return {"summary": f"{len(state['notes'])} note(s) so far"}


builder = StateGraph(State)
builder.add_node("count_notes", count_notes)
builder.add_edge(START, "count_notes")
builder.add_edge("count_notes", END)

first_input = {"notes": ["Buy milk"]}
second_input = {"notes": ["Call Sara"]}

checkpointer = MemorySaver()                               # 1. a place to save
graph = builder.compile(checkpointer=checkpointer)         # 2. attach it at compile

config = {"configurable": {"thread_id": "chat-001"}}       # 3. a thread key per invoke
first_result = graph.invoke(first_input, config=config)    # starts or continues chat-001
second_result = graph.invoke(second_input, config=config)  # continues the SAME chat-001

print("first: ", first_result)
print("second:", second_result)

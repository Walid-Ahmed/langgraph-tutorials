# 02_custom_reducer.py: reducers on the schema (Chapter 3, Listing 3.2).
# Same node as 01_state_without_reducer.py; now count adds and animals concatenates.
# No API key needed. Run from the repository root:
#   python "2-Reducer/02_custom_reducer.py"

from typing import Annotated
from typing_extensions import TypedDict
from operator import add
from langgraph.graph import StateGraph, START, END


def custom_increment(current: int, new: int) -> int:
    return current + new          # add, don't replace


class StateWithCustomReducer(TypedDict):
    count: Annotated[int, custom_increment]   # our rule: add
    animals: Annotated[list[str], add]        # operator.add on lists = concatenate


def node_to_update(state: StateWithCustomReducer) -> dict:
    print("Node received state:", state)
    return {"count": 1, "animals": ["cat"]}


graph = StateGraph(StateWithCustomReducer)
graph.add_node("update_node", node_to_update)
graph.add_edge(START, "update_node")
graph.add_edge("update_node", END)
app = graph.compile()

initial_state = {"count": 5, "animals": ["lion", "tiger"]}
final_state = app.invoke(initial_state)

print("Final State:", final_state)

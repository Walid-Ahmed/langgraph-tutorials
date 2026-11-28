# 01_state_without_reducer.py: the default merge rule (Chapter 3, Listing 3.1).
# With no reducer, a node's return value REPLACES each field it names.
# No API key needed. Run from the repository root:
#   python "2-Reducer/01_state_without_reducer.py"

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class StateWithoutReducer(TypedDict):
    count: int
    animals: list[str]                # a list whose items are all strings (str)


def node_to_update(state: StateWithoutReducer) -> dict:
    # Ignore whatever came in; return brand-new values.
    return {"count": 1, "animals": ["cat"]}


graph = StateGraph(StateWithoutReducer)
graph.add_node("update_node", node_to_update)
graph.add_edge(START, "update_node")
graph.add_edge("update_node", END)
app = graph.compile()

initial_state = {"count": 5, "animals": ["lion", "tiger"]}
final_state = app.invoke(initial_state)

print(f"Initial State: {initial_state}")
print(f"Final State:   {final_state}")

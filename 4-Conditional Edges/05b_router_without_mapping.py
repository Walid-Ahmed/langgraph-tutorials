# 05b_router_without_mapping.py: Listing 4.1 with the mapping left out (Chapter 4, Listing 4.3).
# With only two arguments, the router must return node names itself, and its Literal return
# type tells LangGraph which nodes it can return. Same graph, same run as Listing 4.1.
# No API key needed. Run from the repository root:
#   python "4-Conditional Edges/05b_router_without_mapping.py"

from typing import Literal

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class AgentState(TypedDict):
    answer: str
    score: int
    result: str


def grade_node(state: AgentState) -> dict:
    # Fake grading: mention "RAG" and you pass.
    score = 90 if "rag" in state["answer"].lower() else 50
    return {"score": score}


def pass_node(state: AgentState) -> dict:
    return {"result": "Passed ✅"}


def retry_node(state: AgentState) -> dict:
    return {"result": "Retry needed 🔁"}


# Literal[...]: the function returns one of exactly these strings, and they are node names.
def route_after_grade(state: AgentState) -> Literal["pass_node", "retry_node"]:
    if state["score"] >= 70:
        return "pass_node"
    return "retry_node"


graph = StateGraph(AgentState)
graph.add_node("grade_node", grade_node)
graph.add_node("pass_node", pass_node)
graph.add_node("retry_node", retry_node)

graph.add_edge(START, "grade_node")
graph.add_conditional_edges("grade_node", route_after_grade)   # two arguments: no mapping
graph.add_edge("pass_node", END)
graph.add_edge("retry_node", END)
app = graph.compile()

initial_state = {"answer": "RAG means retrieval augmented generation.", "score": 0, "result": ""}
final_state = app.invoke(initial_state)
print("Final State:", final_state)

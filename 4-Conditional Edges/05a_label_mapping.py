# 05a_label_mapping.py: a router that returns keys, not node names (Chapter 4, Listing 4.2).
# The same router is wired twice; only the mapping decides where "bad" goes.
# No API key needed. Run from the repository root:
#   python "4-Conditional Edges/05a_label_mapping.py"

from typing_extensions import TypedDict

from langgraph.graph import END, START, StateGraph


class AgentState(TypedDict):
    answer: str
    score: int
    result: str


def grade_node(state: AgentState) -> dict:
    return {"score": 90 if "rag" in state["answer"].lower() else 50}


def pass_node(state: AgentState) -> dict:
    return {"result": "Passed"}


def retry_node(state: AgentState) -> dict:
    return {"result": "Retry needed"}


def review_node(state: AgentState) -> dict:
    return {"result": "Sent to a human reviewer"}


def route_after_grade(state: AgentState) -> str:
    # The router knows about quality. It does not know any node's name.
    return "good" if state["score"] >= 70 else "bad"


def build(mapping: dict[str, str]):          # a dict whose keys and values are both strings
    graph = StateGraph(AgentState)
    graph.add_node("grade_node", grade_node)
    workers = {"pass_node": pass_node, "retry_node": retry_node, "review_node": review_node}
    for name in mapping.values():                # add only the nodes this mapping can reach
        graph.add_node(name, workers[name])
        graph.add_edge(name, END)
    graph.add_edge(START, "grade_node")
    # The mapping is the only place a key meets a node name.
    graph.add_conditional_edges("grade_node", route_after_grade, mapping)
    return graph.compile()


if __name__ == "__main__":                      # run this part only when the file is run directly
    weak_answer = {"answer": "I am not sure.", "score": 0, "result": ""}

    retry_mapping = {"good": "pass_node", "bad": "retry_node"}
    first = build(retry_mapping)
    first_result = first.invoke(weak_answer)
    print("bad -> retry_node :", first_result["result"])

    # Same router, one dictionary entry changed.
    review_mapping = {"good": "pass_node", "bad": "review_node"}
    second = build(review_mapping)
    second_result = second.invoke(weak_answer)
    print("bad -> review_node:", second_result["result"])

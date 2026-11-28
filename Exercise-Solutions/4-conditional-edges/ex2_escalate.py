# Run from the repository root:
#   python "Exercise-Solutions/4-conditional-edges/ex2_escalate.py"
#
# Exercise 4.2 — Hand off instead of giving up (Appendix B, Listing B.9)
#
# What it shows: Listing 4.3's loop, with the give-up exit routed to a new
# escalate_node instead of straight to END. The run that never passes now
# ends with a result that says what happened, not a stale "Retry needed".
# Only three things change: one node, one mapping entry, one edge.
# No API key needed.

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

MAX_ATTEMPTS = 3
KEYWORDS = ["retrieval", "augmented", "generation"]

class AgentState(TypedDict):
    answer: str
    score: int
    attempts: int
    result: str

def grade_node(state: AgentState) -> dict:
    found = [word for word in KEYWORDS if word in state["answer"].lower()]
    score = 30 * len(found)
    attempts = state["attempts"] + 1
    print(f"  attempt {attempts}: score {score}  ({state['answer']!r})")
    return {"score": score, "attempts": attempts}

def retry_node(state: AgentState) -> dict:
    missing = [word for word in KEYWORDS if word not in state["answer"].lower()]
    return {"answer": f"{state['answer']} {missing[0]}", "result": "Retry needed"}

def pass_node(state: AgentState) -> dict:
    return {"result": "Passed"}

def escalate_node(state: AgentState) -> dict:          # NEW: the hand-off
    return {"result": f"Needs a human (score {state['score']} "
                      f"after {state['attempts']} attempts)"}

def route_after_grade(state: AgentState) -> str:
    if state["score"] >= 70:
        return "pass_node"
    if state["attempts"] >= MAX_ATTEMPTS:
        return "give_up"
    return "retry_node"

graph = StateGraph(AgentState)
graph.add_node("grade_node", grade_node)
graph.add_node("retry_node", retry_node)
graph.add_node("pass_node", pass_node)
graph.add_node("escalate_node", escalate_node)          # NEW

graph.add_edge(START, "grade_node")
mapping = {"pass_node": "pass_node", "retry_node": "retry_node",
           "give_up": "escalate_node"}                  # CHANGED: was END
graph.add_conditional_edges("grade_node", route_after_grade, mapping)
graph.add_edge("retry_node", "grade_node")
graph.add_edge("pass_node", END)
graph.add_edge("escalate_node", END)                    # NEW
app = graph.compile()

config = {"recursion_limit": 25}

initial_state = {"answer": "I am not sure.", "score": 0, "attempts": 0, "result": ""}
result = app.invoke(initial_state, config=config)
print("Final State:", result)

# 06_retry_loop.py: a loop with a counted exit and a recursion limit (Chapter 4, Listing 4.3).
# retry_node points back at grade_node; the router exits on a pass or after MAX_ATTEMPTS.
# No API key needed. Run from the repository root:
#   python "4-Conditional Edges/06_retry_loop.py"

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END

MAX_ATTEMPTS = 3                                    # the counted exit
KEYWORDS = ["retrieval", "augmented", "generation"]


class AgentState(TypedDict):
    answer: str
    score: int
    attempts: int                                   # NEW: how many grading passes so far
    result: str


def grade_node(state: AgentState) -> dict:
    # Fake grading: 30 points for each keyword the answer mentions.
    # A list comprehension: keep each keyword that appears in the answer.
    found = [word for word in KEYWORDS if word in state["answer"].lower()]
    score = 30 * len(found)
    attempts = state["attempts"] + 1                # count this pass
    # !r prints the answer with its quotes, so you can see exactly what was graded.
    print(f"  attempt {attempts}: score {score}  ({state['answer']!r})")
    return {"score": score, "attempts": attempts}


def retry_node(state: AgentState) -> dict:
    # Fake revision: add the first missing keyword to the answer.
    missing = [word for word in KEYWORDS if word not in state["answer"].lower()]
    return {"answer": f"{state['answer']} {missing[0]}", "result": "Retry needed"}


def pass_node(state: AgentState) -> dict:
    return {"result": "Passed"}


def route_after_grade(state: AgentState) -> str:
    if state["score"] >= 70:
        return "pass_node"          # good enough: exit with a pass
    if state["attempts"] >= MAX_ATTEMPTS:
        return "give_up"            # tries used up: exit without a pass
    return "retry_node"             # otherwise loop back and try again


graph = StateGraph(AgentState)
graph.add_node("grade_node", grade_node)
graph.add_node("retry_node", retry_node)
graph.add_node("pass_node", pass_node)

graph.add_edge(START, "grade_node")
# The mapping: "give_up" is a key with no node of its own; it leads straight to END.
mapping = {"pass_node": "pass_node", "retry_node": "retry_node", "give_up": END}
graph.add_conditional_edges("grade_node", route_after_grade, mapping)
graph.add_edge("retry_node", "grade_node")         # the backward edge: this makes the loop
graph.add_edge("pass_node", END)
app = graph.compile()

config = {"recursion_limit": 25}                    # the backstop, set on every run

for start in ["RAG is about retrieval.", "I am not sure."]:
    initial_state = {"answer": start, "score": 0, "attempts": 0, "result": ""}
    print(f"Start: {start!r}")
    final_state = app.invoke(initial_state, config=config)
    print("Final State:", final_state)
    print()

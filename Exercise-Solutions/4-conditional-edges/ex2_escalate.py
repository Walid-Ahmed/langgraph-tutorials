# Run from the repository root:
#   python "Exercise-Solutions/4-conditional-edges/ex2_escalate.py"
#
# Exercise 4.2 — Hand off instead of giving up (Appendix B, Listing B.9)
#
# What it shows: Listing 4.3's loop, with the give-up exit routed to a new
# escalate_node instead of straight to END. The reply that never passes now
# ends with a result that says what happened, not a stale "Retry needed".
# Only three things change: one node, one mapping entry, one edge.
# Needs OPENAI_API_KEY in the repository-root .env file (retry_node calls a model).

from typing_extensions import TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

load_dotenv()                                       # reads OPENAI_API_KEY from .env
llm = ChatOpenAI(model="gpt-4o", temperature=0)     # built once, reused by every call

MAX_ATTEMPTS = 3                                    # the counted exit
# What every refund reply must contain, most important first.
REQUIRED_POINTS = ["sorry", "5 business days", "order number"]


class ReplyState(TypedDict):
    draft: str          # the reply being reviewed
    score: int          # written by grade_node
    attempts: int       # how many gradings so far
    result: str         # "Passed" or "Retry needed"


def missing_points(draft: str) -> list[str]:        # list[str]: a list of strings
    # A list comprehension: keep each required point the draft doesn't contain.
    return [point for point in REQUIRED_POINTS if point not in draft.lower()]


def grade_node(state: ReplyState) -> dict:
    # The check is plain code: each required point present earns a third of 100.
    found = len(REQUIRED_POINTS) - len(missing_points(state["draft"]))
    score = round(100 * found / len(REQUIRED_POINTS))
    attempts = state["attempts"] + 1                # count this grading
    print(f"  attempt {attempts}: score {score}")
    print(f"    {state['draft']}")
    return {"score": score, "attempts": attempts}


def retry_node(state: ReplyState) -> dict:
    # Like a reviewer, name the most important missing point, and let the model rewrite.
    point = missing_points(state["draft"])[0]
    prompt = (f"Revise this customer support reply so it includes the exact words '{point}'. "
              "Change as little as possible and add nothing else. "
              f"Reply with the revised text only.\n\n{state['draft']}")
    return {"draft": llm.invoke(prompt).content, "result": "Retry needed"}


def pass_node(state: ReplyState) -> dict:
    return {"result": "Passed"}


def escalate_node(state: ReplyState) -> dict:      # NEW: the hand-off
    return {"result": f"Needs a human (score {state['score']} "
                      f"after {state['attempts']} attempts)"}


def route_after_grade(state: ReplyState) -> str:
    if state["score"] >= 70:
        return "pass"               # good enough: exit with a pass
    if state["attempts"] >= MAX_ATTEMPTS:
        return "give_up"            # gradings used up: exit without a pass
    return "retry"                  # otherwise send it back for a revision


graph = StateGraph(ReplyState)
graph.add_node("grade_node", grade_node)
graph.add_node("retry_node", retry_node)
graph.add_node("pass_node", pass_node)
graph.add_node("escalate_node", escalate_node)      # NEW

graph.add_edge(START, "grade_node")
mapping = {"pass": "pass_node", "retry": "retry_node",
           "give_up": "escalate_node"}              # CHANGED: was END
graph.add_conditional_edges("grade_node", route_after_grade, mapping)
graph.add_edge("retry_node", "grade_node")         # the backward edge: this makes the loop
graph.add_edge("pass_node", END)
graph.add_edge("escalate_node", END)                # NEW
app = graph.compile()

config = {"recursion_limit": 25}                    # the backstop, set on every run

initial_state = {"draft": "Thanks for contacting us about your refund.",
                 "score": 0, "attempts": 0, "result": ""}
result = app.invoke(initial_state, config=config)
print("Final State:", result)

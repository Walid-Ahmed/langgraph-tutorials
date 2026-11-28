# 06_retry_loop.py: a review loop where a model revises the draft (Chapter 4, Listing 4.4).
# A check written in code grades a support reply; retry_node asks a model to add one missing point.
# The router exits on a pass or after MAX_ATTEMPTS gradings; the recursion limit is the backstop.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "4-Conditional Edges/06_retry_loop.py"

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

graph.add_edge(START, "grade_node")
# The mapping: three keys of the router's own; "give_up" has no node and leads straight to END.
mapping = {"pass": "pass_node", "retry": "retry_node", "give_up": END}
graph.add_conditional_edges("grade_node", route_after_grade, mapping)
graph.add_edge("retry_node", "grade_node")         # the backward edge: this makes the loop
graph.add_edge("pass_node", END)
app = graph.compile()

config = {"recursion_limit": 25}                    # the backstop, set on every run

drafts = [
    "We're sorry about the double charge. Your refund will arrive within 5 business days.",
    "Thanks for contacting us about your refund.",
]
for draft in drafts:
    initial_state = {"draft": draft, "score": 0, "attempts": 0, "result": ""}
    print(f"Start: {draft!r}")                      # !r prints the text with its quotes
    final_state = app.invoke(initial_state, config=config)
    print("Final State:", final_state)
    print()

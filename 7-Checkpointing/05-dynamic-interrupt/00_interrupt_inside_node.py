# 00_interrupt_inside_node.py: pause inside a node with interrupt(), resume with Command(resume=...) (Chapter 9, section 9.8).
# A draft is rejected once with feedback, revised, then approved. No model call.
# No API key needed. Run from the repository root:
#   python "7-Checkpointing/05-dynamic-interrupt/00_interrupt_inside_node.py"

from typing import Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict):
    draft: str
    approved: bool
    feedback: str


def create_draft(state: State) -> dict:
    print("create_draft ran")
    return {"draft": "Hi Sam, the Q3 report is attached."}


def human_review(state: State) -> dict:
    print("human_review started")          # runs again on every resume
    # Pause here. The dict is what the caller sees under "__interrupt__".
    decision = interrupt({"question": "Approve this draft?", "draft": state["draft"]})
    # On resume, interrupt() returns the value passed in Command(resume=...):
    # see steps 2 and 3 at the bottom of the file.
    return {"approved": decision["approved"], "feedback": decision.get("feedback", "")}


def route_after_review(state: State) -> Literal["finalize", "revise"]:
    return "finalize" if state["approved"] else "revise"


def revise(state: State) -> dict:
    print("revise ran")                     # a real graph would ask a model to rewrite
    return {"draft": f"{state['draft']} {state['feedback']}"}


def finalize(state: State) -> dict:
    print("finalize ran")
    return {}


builder = StateGraph(State)
builder.add_node("create_draft", create_draft)
builder.add_node("human_review", human_review)
builder.add_node("revise", revise)
builder.add_node("finalize", finalize)
builder.add_edge(START, "create_draft")
builder.add_edge("create_draft", "human_review")
builder.add_conditional_edges("human_review", route_after_review)   # returns node names
builder.add_edge("revise", "human_review")        # every revision goes back for review
builder.add_edge("finalize", END)

graph = builder.compile(checkpointer=MemorySaver())   # interrupt() needs a checkpointer
config = {"configurable": {"thread_id": "dynamic-interrupt-demo"}}

# 1. Run until the node calls interrupt().
initial_state = {"draft": "", "approved": False, "feedback": ""}
result = graph.invoke(initial_state, config)
print("Paused with:", result["__interrupt__"][0].value)

# 2. Reject with feedback. The run resumes inside human_review, routes to revise,
#    and pauses again when the revised draft comes back for review.
rejection = Command(resume={"approved": False, "feedback": "Comments are due Friday."})
result = graph.invoke(rejection, config)
print("Paused with:", result["__interrupt__"][0].value)

# 3. Approve. This time the router sends the run to finalize and END.
approval = Command(resume={"approved": True})
result = graph.invoke(approval, config)
print("Final draft:", result["draft"])

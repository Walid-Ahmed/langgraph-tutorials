# Run from the repository root:
#   python "7-Checkpointing/05-dynamic-interrupt/00_interrupt_inside_node.py"
#
# What it does:
#   Drafts a short email, then pauses INSIDE the human_review node with
#   interrupt(). The caller sees the draft, answers with Command(resume=...),
#   and the graph continues from the same node: the first answer rejects the
#   draft with feedback, the second approves the revised one.
#
# What it demonstrates (Chapter 9 — human-in-the-loop, the dynamic pause):
#   - interrupt(payload) pauses a run from inside a node and hands payload to the caller
#   - Command(resume=value) continues the run; interrupt() returns that value
#   - on resume the paused node runs again FROM ITS FIRST LINE, so code before
#     interrupt() runs twice (the print below shows it)
#   - interrupt() needs a checkpointer and a thread_id, like interrupt_before
#
# Prerequisites:
#   None beyond requirements.txt. No model call, no API key.
#
# Expected output:
#   create_draft ran
#   human_review started
#   Paused with: {'question': 'Approve this draft?', 'draft': 'Hi Sam, the Q3 report is attached.'}
#   human_review started
#   revise ran
#   human_review started
#   Paused with: {'question': 'Approve this draft?', 'draft': 'Hi Sam, the Q3 report is attached. Comments are due Friday.'}
#   human_review started
#   finalize ran
#   Final draft: Hi Sam, the Q3 report is attached. Comments are due Friday.

from typing import TypedDict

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
    # On resume, interrupt() returns whatever the caller put in Command(resume=...).
    return {"approved": decision["approved"], "feedback": decision.get("feedback", "")}


def route_after_review(state: State) -> str:
    return "finalize" if state["approved"] else "revise"


def revise(state: State) -> dict:
    print("revise ran")
    # A real graph would ask a model to rewrite; appending the note keeps the demo key-free.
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
builder.add_conditional_edges("human_review", route_after_review,
                              {"finalize": "finalize", "revise": "revise"})
builder.add_edge("revise", "human_review")        # every revision goes back for review
builder.add_edge("finalize", END)

graph = builder.compile(checkpointer=MemorySaver())   # interrupt() needs a checkpointer
config = {"configurable": {"thread_id": "dynamic-interrupt-demo"}}

# 1. Run until the node calls interrupt().
result = graph.invoke({"draft": "", "approved": False, "feedback": ""}, config)
print("Paused with:", result["__interrupt__"][0].value)

# 2. Reject with feedback. The run resumes inside human_review, routes to revise,
#    and pauses again when the revised draft comes back for review.
result = graph.invoke(Command(resume={"approved": False,
                                      "feedback": "Comments are due Friday."}), config)
print("Paused with:", result["__interrupt__"][0].value)

# 3. Approve. This time the router sends the run to finalize and END.
result = graph.invoke(Command(resume={"approved": True}), config)
print("Final draft:", result["draft"])

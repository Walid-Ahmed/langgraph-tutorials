# A small planner graph: draft a plan, pause for approval, save it, run it.
#
# Chapter 16 uses it to show every way an endpoint can reach a graph. A chat
# message starts the agent from the beginning (draft). An approval resumes a
# paused run from where it stopped (review). A RUN_PLAN command enters the
# graph part way through (run_plan), skipping the drafting agent. Inside the
# run, plain code fills the placeholder whose value is already known (the
# user's name), and the model is called only for the ones that need judgement.
#
# Before you run this:
#    python -m pip install -e ".[backend]"
#    from 13-Agent-Server/pending-command-demo/
#    export OPENAI_API_KEY=...   (the draft and the {suggest: ...} steps call the model)
#
# It is not run on its own. planner/app.py compiles it with a checkpointer:
#    uvicorn planner.app:app --port 8001
#
# Expected: see planner/app.py and the curl commands in README.md.

import re
from typing import Annotated

from langchain_core.messages import AnyMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt
from pydantic import BaseModel
from typing_extensions import TypedDict


class PlanState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]  # the request that starts a draft
    owner: str  # the user's name, set by the backend from the login, never by the model
    plan: list[str]  # the steps, placeholders and all
    status: str  # "draft", "saved", "rejected" or "done"
    pending_command: dict | None  # {"type": "RUN_PLAN"} from the Run plan button
    todo: list[str]  # the plan with every placeholder filled in


class Plan(BaseModel):
    """The shape the drafting model must answer in."""

    steps: list[str]


DRAFT_PROMPT = """Turn the user's request into a plan of 3 to 5 steps.
Every step is one full sentence that starts with {owner}, which stands for the user's name.
When a step needs an idea, such as a gift or a restaurant, don't choose it. Write
{suggest: what is needed} inside the sentence instead, where the idea's name would go,
so the sentence still reads well once the idea replaces it. Never leave it on its own.
Put it only where a name fits, such as after "at" or "from", never after "that" or "such as".
Write in the third person, about {owner}: never "you", "your", "I" or "my".
Keep the people the request names, as {owner}'s: "my mom" becomes "{owner}'s mom",
and name that person in at least one step.

Example request: plan a team lunch on Friday
Example steps:
{owner} books a table at {suggest: a quiet restaurant for eight people} for Friday.
{owner} sends the invitation to the team.
{owner} orders {suggest: a cake for a team celebration} for dessert."""

SUGGEST = re.compile(r"\{suggest:\s*([^}]+)\}")


def make_model():
    """A function, so the model is only built when a run needs it."""
    return ChatOpenAI(model="gpt-4o-mini", temperature=0)


def draft(state: PlanState) -> PlanState:
    """The agent, from the beginning: free text in, a plan with placeholders out."""
    planner = make_model().with_structured_output(Plan)
    plan = planner.invoke([SystemMessage(DRAFT_PROMPT), *state["messages"]])
    return {"plan": plan.steps, "status": "draft"}


def review(state: PlanState) -> PlanState:
    """Pause until a person answers. Saving the plan is plain code, no model."""
    # interrupt() stops the run here. The approve endpoint resumes it with
    # Command(resume="approve") or "reject", and that value is returned here.
    decision = interrupt({"plan": state["plan"]})
    if decision == "approve":
        return {"status": "saved"}  # the checkpointer stores it with the thread
    return {"plan": [], "status": "rejected"}


def suggest(match: re.Match) -> str:
    """A placeholder that needs judgement: ask the model for a short idea."""
    need = match.group(1)  # the text after "suggest:", e.g. "a gift for a gardener"
    reply = make_model().invoke(
        f"Suggest {need}. Reply with only its name, at most five words, "
        "with no label, colon or quotation marks."
    )
    return reply.content.strip().rstrip(".")


def fill(step: str, owner: str) -> str:
    """Fill one step: known values by code, judgement by the model."""
    # A known value: plain code. No model call, so it can't come out wrong.
    step = step.replace("{owner}", owner)
    # Only {suggest: ...} placeholders reach the model, one call each.
    return SUGGEST.sub(suggest, step)


def run_plan(state: PlanState) -> PlanState:
    """A command enters the graph here, part way through, skipping the draft."""
    if state.get("status") != "saved":
        raise ValueError("No saved plan to run")
    todo = [fill(step, state.get("owner", "you")) for step in state["plan"]]
    return {"todo": todo, "status": "done", "pending_command": None}


def start_point(state: PlanState) -> str:
    """Where the run enters: a RUN_PLAN command skips straight to run_plan."""
    command = state.get("pending_command") or {}
    return "run_plan" if command.get("type") == "RUN_PLAN" else "draft"


builder = StateGraph(PlanState)
builder.add_node("draft", draft)
builder.add_node("review", review)
builder.add_node("run_plan", run_plan)
builder.add_conditional_edges(START, start_point, ["draft", "run_plan"])
builder.add_edge("draft", "review")
builder.add_edge("review", END)
builder.add_edge("run_plan", END)

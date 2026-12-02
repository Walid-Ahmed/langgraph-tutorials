# The planner's URLs: four ways an endpoint can reach a graph.
#
# GET  /api/plan          reads the saved plan. No node runs and no model.
# POST /api/plans         sends free text: the agent drafts from the beginning,
#                         and the run pauses for approval.
# POST /api/plans/approve resumes the paused run where it stopped.
# POST /api/plans/run     sends a RUN_PLAN command: the run enters part way
#                         through, at run_plan, and never calls the drafting agent.
#
# Before you run this:
#    python -m pip install -e ".[backend]"
#    from 13-Agent-Server/pending-command-demo/
#    export OPENAI_API_KEY=...
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    uvicorn planner.app:app --port 8001
#
# Expected (curl commands in README.md): a draft with {owner}, {today} and
# {suggest: ...} placeholders and "waiting for approval"; then "saved"; then
# a to-do list with the name and date filled by code and each suggestion by
# the model. The wording of the plan and the ideas varies from run to run.

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel, Field

from backend.auth import current_user
from planner.graph import builder


@asynccontextmanager
async def lifespan(app: FastAPI):
    # interrupt() needs a checkpointer: the paused run is saved there until it resumes.
    app.state.graph = builder.compile(checkpointer=InMemorySaver())
    yield


app = FastAPI(title="Planner", lifespan=lifespan)


class PlanIn(BaseModel):
    request: str = Field(min_length=1, max_length=300)


class ApproveIn(BaseModel):
    approve: bool


def config_for(user_id: str) -> dict:
    """One planner thread per user, chosen by the backend."""
    return {"configurable": {"thread_id": f"planner-{user_id}"}}


@app.get("/api/plan")
async def read_plan(request: Request, user_id: str = Depends(current_user)) -> dict:
    # Not at all: read the saved state. No node runs, no model is called.
    snapshot = await request.app.state.graph.aget_state(config_for(user_id))
    return {key: snapshot.values.get(key) for key in ("status", "plan", "todo")}


@app.post("/api/plans")
async def draft_plan(
    plan_in: PlanIn, request: Request, user_id: str = Depends(current_user)
) -> dict:
    # From the beginning: free text goes into messages, START sends it to the agent.
    state = await request.app.state.graph.ainvoke(
        {
            "messages": [{"role": "user", "content": plan_in.request}],
            "owner": user_id.title(),
            "pending_command": None,  # a request, not a command
        },
        config_for(user_id),
    )
    # The run stopped at interrupt(); the result says so under "__interrupt__".
    waiting = "__interrupt__" in state
    return {"status": "waiting for approval" if waiting else state["status"], "plan": state["plan"]}


@app.post("/api/plans/approve")
async def approve_plan(
    approve_in: ApproveIn, request: Request, user_id: str = Depends(current_user)
) -> dict:
    graph = request.app.state.graph
    snapshot = await graph.aget_state(config_for(user_id))
    if "review" not in snapshot.next:  # snapshot.next: the nodes still to run
        raise HTTPException(409, "No plan is waiting for approval")
    # From where it paused: Command(resume=...) is the value interrupt() returns.
    answer = "approve" if approve_in.approve else "reject"
    state = await graph.ainvoke(Command(resume=answer), config_for(user_id))
    return {"status": state["status"], "plan": state["plan"]}


@app.post("/api/plans/run")
async def run_plan(request: Request, user_id: str = Depends(current_user)) -> dict:
    # Part way through: the command makes START skip the draft and go to run_plan.
    try:
        state = await request.app.state.graph.ainvoke(
            {"pending_command": {"type": "RUN_PLAN"}}, config_for(user_id)
        )
    except ValueError as err:  # nothing saved yet
        raise HTTPException(409, str(err))
    return {"status": state["status"], "todo": state["todo"]}

"""HTTP API for the Smart Travel Planner.

    GET  /health   is the service up, and are the agents usable?
    POST /plan     send a travel request, get the generated plan back

The routes stay thin on purpose: all the work is in PlannerService.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status

from travel_planner.config import settings
from travel_planner.schemas import HealthResponse, PlanRequest, PlanResponse
from travel_planner.service import PlannerService

planner = PlannerService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build the agents once, and share them across every request."""
    planner.start()
    print(
        f"[travel-planner] "
        + (f"ready on {planner.model_name}" if planner.ready else f"degraded: {planner.error}"),
        flush=True,
    )
    try:
        yield
    finally:
        planner.stop()


app = FastAPI(
    title="Smart Travel Planner API",
    description=(
        "A multi-agent travel planner (SubAgents pattern): one supervisor "
        "coordinates flights, hotels, activities and itinerary specialists.\n\n"
        "Travel data is mocked - **Tokyo** and **Paris** are the destinations "
        "with data behind them.\n\n"
        "Conversations are kept per `thread_id`: omit it to start a new one, "
        "send back the id from a reply to continue it."
    ),
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse, tags=["meta"], summary="Health check")
def health() -> HealthResponse:
    """Always 200. Reports `degraded` when the agents could not be built,
    so a missing API key is visible without reading the server logs."""
    return HealthResponse(
        status="ok" if planner.ready else "degraded",
        model=planner.model_name,
        agents_ready=planner.ready,
        detail=planner.error,
    )


@app.post(
    "/plan",
    response_model=PlanResponse,
    tags=["planner"],
    summary="Generate a travel plan",
    responses={
        502: {"description": "An agent ran and failed (usually the model provider)"},
        503: {"description": "Agents are unavailable (usually a missing API key)"},
    },
)
def plan(payload: PlanRequest) -> PlanResponse:
    """Run the full multi-agent workflow and return the plan.

    The supervisor decides which specialists to call, so a complete trip
    request normally triggers all four; a narrow one ("just find hotels in
    Paris") triggers only the relevant specialist. Blocks until done.
    """
    if not planner.ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Agents unavailable: {planner.error}",
        )
    try:
        result = planner.plan(payload.message, payload.thread_id)
    except Exception as exc:  # noqa: BLE001 - upstream model/tool failure
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Agent call failed: {type(exc).__name__}: {exc}",
        ) from exc

    return PlanResponse(
        thread_id=result.thread_id,
        reply=result.reply,
        tools_used=result.tools_used,
    )

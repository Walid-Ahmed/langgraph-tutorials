"""Minimal HTTP API for the Smart Travel Planner.

Two endpoints:

    GET  /health   is the service up, and are the agents usable?
    POST /plan     send a travel request, get the generated plan back

Run it:

    uvicorn api:app --reload        # then http://127.0.0.1:8000/docs

The supervisor and its four specialists are built once at startup and
shared by every request.
"""

from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

# main.py does not load .env; this API does.
load_dotenv()

MODEL_NAME = os.getenv("TRAVEL_PLANNER_MODEL", "openai:gpt-4o-mini")

#: provider prefix of a `provider:model` string -> the key it needs
PROVIDER_KEYS = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "groq": "GROQ_API_KEY",
    "mistralai": "MISTRAL_API_KEY",
}


# --------------------------------------------------------------------- models


class PlanRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=4000,
        description="What you want planned, in plain language.",
    )
    thread_id: str | None = Field(
        default=None,
        description="Pass back the id from a previous reply to continue that conversation.",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Plan a 5-day trip to Tokyo for me and my wife. "
                "We love food and culture. Mid-range budget, around $3000 total.",
                "thread_id": None,
            }
        }
    )


class PlanResponse(BaseModel):
    thread_id: str = Field(description="Send this back to ask a follow-up.")
    reply: str = Field(description="The supervisor's synthesized travel plan.")
    tools_used: list[str] = Field(
        default_factory=list,
        description="Which specialists the supervisor called, in order.",
    )


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model: str
    agents_ready: bool
    detail: str | None = Field(
        default=None, description="Why the service is degraded, when it is."
    )


# ---------------------------------------------------------------------- state


class _State:
    """Holds the one supervisor instance, plus why it failed if it did."""

    supervisor: Any = None
    error: str | None = "not started"


state = _State()


def _missing_key(model_name: str) -> str | None:
    provider = model_name.split(":", 1)[0] if ":" in model_name else "openai"
    var = PROVIDER_KEYS.get(provider)
    return var if var and not os.getenv(var) else None


def _message_text(message: Any) -> str:
    """Text of a LangChain message.

    `isinstance` is checked before `callable` on purpose: in langchain 1.x
    `.text` is a property returning a callable str subclass, and calling it
    emits a deprecation warning.
    """
    text = getattr(message, "text", None)
    if isinstance(text, str):
        if text.strip():
            return text
    elif callable(text):  # older versions exposed .text() as a method
        try:
            value = text()
        except TypeError:
            value = None
        if isinstance(value, str) and value.strip():
            return value

    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") in (None, "text")
        )
    return ""


def _tools_used(messages: list[Any]) -> list[str]:
    names: list[str] = []
    for message in messages:
        for call in getattr(message, "tool_calls", None) or []:
            name = call.get("name") if isinstance(call, dict) else getattr(call, "name", None)
            if name and name not in names:
                names.append(name)
    return names


# ------------------------------------------------------------------------ app


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build the agents once. A missing key degrades the service, not crashes it."""
    missing = _missing_key(MODEL_NAME)
    if missing:
        state.error = (
            f"{missing} is not set. Export it or put it in a .env file, then restart."
        )
    else:
        try:
            from supervisor import create_supervisor_agent

            state.supervisor = create_supervisor_agent(
                model_name=MODEL_NAME, use_memory=True
            )
            state.error = None
        except Exception as exc:  # noqa: BLE001 - reported through /health
            state.supervisor = None
            state.error = f"{type(exc).__name__}: {exc}"

    print(
        f"[travel-planner] {'ready on ' + MODEL_NAME if state.supervisor else 'degraded: ' + str(state.error)}",
        flush=True,
    )
    try:
        yield
    finally:
        state.supervisor = None


app = FastAPI(
    title="Smart Travel Planner API",
    description=(
        "A multi-agent travel planner (SubAgents pattern): one supervisor "
        "coordinates flights, hotels, activities and itinerary specialists.\n\n"
        "Travel data is mocked — **Tokyo** and **Paris** are the destinations "
        "with data behind them."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse, tags=["meta"], summary="Health check")
def health() -> HealthResponse:
    """Always 200. Reports `degraded` when the agents could not be built,
    so a missing API key is visible without reading the server logs."""
    ready = state.supervisor is not None
    return HealthResponse(
        status="ok" if ready else "degraded",
        model=MODEL_NAME,
        agents_ready=ready,
        detail=state.error,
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
    if state.supervisor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Agents unavailable: {state.error}",
        )

    thread_id = payload.thread_id or str(uuid.uuid4())
    try:
        result = state.supervisor.invoke(
            {"messages": [{"role": "user", "content": payload.message}]},
            config={"configurable": {"thread_id": thread_id}},
        )
    except Exception as exc:  # noqa: BLE001 - upstream model/tool failure
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Agent call failed: {type(exc).__name__}: {exc}",
        ) from exc

    messages = result["messages"]
    return PlanResponse(
        thread_id=thread_id,
        reply=_message_text(messages[-1]),
        tools_used=_tools_used(messages),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)

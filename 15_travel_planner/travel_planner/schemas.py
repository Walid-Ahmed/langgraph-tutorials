"""Request and response shapes for the HTTP API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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
                "message": "Plan a 5-day trip to Tokyo for me and my wife, departing "
                "New York on April 10 2026 and returning April 15. We love food and "
                "culture. Mid-range budget, around $3000 total.",
                "thread_id": None,
            }
        }
    )


class PlanResponse(BaseModel):
    thread_id: str = Field(description="Send this back to ask a follow-up.")
    reply: str = Field(description="The supervisor's synthesized travel plan.")
    tools_used: list[str] = Field(
        default_factory=list,
        description="Specialists called so far in this thread, in order. "
        "Cumulative over the conversation, not just this turn.",
    )


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model: str
    agents_ready: bool
    detail: str | None = Field(
        default=None, description="Why the service is degraded, when it is."
    )

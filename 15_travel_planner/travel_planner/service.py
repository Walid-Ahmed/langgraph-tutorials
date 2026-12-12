"""The planner as a plain object, with no HTTP in sight.

This is the seam between transport and agents: the API below is thin because
everything stateful lives here, and anything else (a CLI, a test, a worker)
can drive the same object.
"""

from dataclasses import dataclass, field
from typing import Any
import uuid

from travel_planner.config import settings
from travel_planner.messages import message_text, tools_used


@dataclass
class PlanResult:
    thread_id: str
    reply: str
    tools_used: list[str] = field(default_factory=list)


class PlannerService:
    """Holds the one supervisor instance, plus why it failed if it did."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.model_name
        self.supervisor: Any = None
        self.error: str | None = "not started"

    @property
    def ready(self) -> bool:
        return self.supervisor is not None

    def start(self) -> None:
        """Build the agents. A missing key degrades the service, not crashes it."""
        missing = settings.missing_key()
        if missing:
            self.supervisor = None
            self.error = (
                f"{missing} is not set. Export it or put it in a .env file, then restart."
            )
            return
        try:
            from travel_planner.agents.supervisor import create_supervisor_agent

            self.supervisor = create_supervisor_agent(model_name=self.model_name)
            self.error = None
        except Exception as exc:  # noqa: BLE001 - surfaced through /health
            self.supervisor = None
            self.error = f"{type(exc).__name__}: {exc}"

    def stop(self) -> None:
        self.supervisor = None

    def plan(self, message: str, thread_id: str | None = None) -> PlanResult:
        """Run the workflow. Blocks until the supervisor is done.

        Raises RuntimeError if the agents were never built.
        """
        if self.supervisor is None:
            raise RuntimeError(self.error or "agents unavailable")

        thread_id = thread_id or str(uuid.uuid4())
        result = self.supervisor.invoke(
            {"messages": [{"role": "user", "content": message}]},
            config={"configurable": {"thread_id": thread_id}},
        )
        messages = result["messages"]
        return PlanResult(
            thread_id=thread_id,
            reply=message_text(messages[-1]),
            tools_used=tools_used(messages),
        )

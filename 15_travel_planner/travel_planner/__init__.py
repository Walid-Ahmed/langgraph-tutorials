"""Smart Travel Planner - a supervisor agent over four travel specialists."""

from travel_planner.config import settings
from travel_planner.agents.supervisor import create_supervisor_agent

__all__ = ["settings", "create_supervisor_agent"]

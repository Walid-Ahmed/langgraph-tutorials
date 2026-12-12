"""The four travel specialists.

Add a specialist by writing its module and adding one line to SPECIALISTS -
the supervisor picks it up from there.
"""

from typing import Any, Callable

from travel_planner.agents.activities import create_activities_agent
from travel_planner.agents.flights import create_flights_agent
from travel_planner.agents.hotels import create_hotels_agent
from travel_planner.agents.itinerary import create_itinerary_agent

#: specialist name -> factory taking a chat model
SPECIALISTS: dict[str, Callable[[Any], Any]] = {
    "flights": create_flights_agent,
    "hotels": create_hotels_agent,
    "activities": create_activities_agent,
    "itinerary": create_itinerary_agent,
}


def build_specialists(model: Any) -> dict[str, Any]:
    """Build every specialist on the given model."""
    return {name: factory(model) for name, factory in SPECIALISTS.items()}


__all__ = [
    "SPECIALISTS",
    "build_specialists",
    "create_flights_agent",
    "create_hotels_agent",
    "create_activities_agent",
    "create_itinerary_agent",
]

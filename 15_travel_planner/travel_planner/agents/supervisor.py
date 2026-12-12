"""The supervisor agent.

It owns no travel logic of its own. It decides which specialist to ask,
then synthesises their answers into one reply. Each specialist is exposed
to it as a tool.
"""

from typing import Any

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

from travel_planner.agents import build_specialists
from travel_planner.config import settings
from travel_planner.messages import message_text
from travel_planner.prompts import SUPERVISOR_PROMPT


def _ask(agent: Any, request: str) -> str:
    """Run one specialist and return its final answer as plain text."""
    result = agent.invoke({"messages": [{"role": "user", "content": request}]})
    return message_text(result["messages"][-1])


def build_supervisor_tools(specialists: dict[str, Any]) -> list:
    """Wrap each specialist as a tool the supervisor can call.

    The tools close over `specialists`, so the agents a supervisor delegates
    to are the ones it was built with. The previous version reached for a
    module-level global instead, which meant a supervisor built on one model
    could silently delegate to specialists built on another.

    These docstrings are the supervisor's routing instructions - the model
    reads them to choose a tool, so they are part of the behaviour.
    """

    @tool
    def search_flights(request: str) -> str:
        """Search for flights to a destination.

        Use this when the user needs to find flights. Pass the full context including:
        - Destination city
        - Travel dates (if mentioned)
        - Budget constraints (if mentioned)
        - Preferences (direct flights, specific airlines, etc.)

        Example: "Find flights to Tokyo, budget around $800, prefer direct flights"
        """
        return _ask(specialists["flights"], request)

    @tool
    def search_hotels(request: str) -> str:
        """Search for hotels and accommodations.

        Use this when the user needs to find places to stay. Pass the full context including:
        - Destination city
        - Traveler type (solo, couple, family, etc.)
        - Budget per night (if mentioned)
        - Preferences (amenities, location, etc.)

        Example: "Find family-friendly hotels in Tokyo, budget $200/night, need pool"
        """
        return _ask(specialists["hotels"], request)

    @tool
    def search_activities(request: str) -> str:
        """Search for things to do, attractions, and restaurants.

        Use this when the user wants to discover activities, experiences, or dining options.
        Pass the full context including:
        - Destination city
        - Interests (culture, food, nature, adventure, etc.)
        - Trip style (relaxed, packed, foodie, etc.)
        - Any specific requests

        Example: "Find cultural activities and good sushi restaurants in Tokyo"
        """
        return _ask(specialists["activities"], request)

    @tool
    def create_itinerary(request: str) -> str:
        """Create and organize a trip itinerary.

        Use this to organize flights, hotels, and activities into a cohesive plan.
        Pass the full context including:
        - All selected components (flight, hotel, activities)
        - Number of days
        - Trip pace preference (relaxed, moderate, packed)
        - Any scheduling preferences

        Example: "Create a 5-day Tokyo itinerary with the selected hotel and activities"
        """
        return _ask(specialists["itinerary"], request)

    return [search_flights, search_hotels, search_activities, create_itinerary]


def create_supervisor_agent(
    model_name: str | None = None,
    use_memory: bool = True,
    checkpointer: Any = None,
):
    """Build the supervisor and the specialists it delegates to.

    Args:
        model_name: `provider:model` string. Defaults to the configured model.
        use_memory: keep per-thread conversation history. Ignored if you pass
            an explicit `checkpointer`.
        checkpointer: supply your own store to survive a restart;
            the default `InMemorySaver` is wiped when the process exits.
    """
    model = init_chat_model(model_name or settings.model_name)
    specialists = build_specialists(model)

    if checkpointer is None and use_memory:
        checkpointer = InMemorySaver()

    return create_agent(
        model,
        tools=build_supervisor_tools(specialists),
        system_prompt=SUPERVISOR_PROMPT,
        checkpointer=checkpointer,
    )

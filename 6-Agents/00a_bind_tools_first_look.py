# 00a_bind_tools_first_look.py: tools bound and asked, never run (Chapter 6, Listing 6.1).
# Four smart-home tools; the model replies with tool_calls, and nothing executes them.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/00a_bind_tools_first_look.py"

from typing import Literal

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

load_dotenv()
DEVICE_LOG: list[str] = []          # a tool body would write here if it ever ran


@tool
def turn_on_light(room: str) -> str:
    """Turn on the lights in one room of the house, e.g. 'kitchen'."""
    DEVICE_LOG.append(f"light on: {room}")
    return f"The {room} light is on."


@tool
def dim_lights(room: str, brightness: int) -> str:
    """Dim the lights in one room to a brightness percentage from 0 (off) to 100 (full)."""
    DEVICE_LOG.append(f"dim {room}: {brightness}%")
    return f"The {room} lights are at {brightness}%."


@tool
def set_thermostat(temperature: float, unit: Literal["C", "F"] = "C") -> str:
    """Set the home thermostat to a target temperature in Celsius (C) or Fahrenheit (F)."""
    DEVICE_LOG.append(f"thermostat: {temperature}{unit}")
    return f"Thermostat set to {temperature}°{unit}."


@tool
def lock_door(door: str) -> str:
    """Lock one door of the house, e.g. 'front' or 'garage'."""
    DEVICE_LOG.append(f"locked: {door}")
    return f"The {door} door is locked."


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools([turn_on_light, dim_lights, set_thermostat, lock_door])

REQUESTS = ["Turn on the kitchen light",
            "Dim the bedroom lights to 30%",
            "I'm cold and it's dark in the living room",
            "What's a good temperature for sleeping?"]

for number, request in enumerate(REQUESTS, start=1):
    response = llm_with_tools.invoke(request)       # one model call, nothing else
    print(f"\nRequest {number}: {request!r}")          # !r prints the text with its quotes
    print("  text:      ", repr(response.content))
    print("  tool_calls:", response.tool_calls)     # printed only, never executed

print(f"\nDevice log: {DEVICE_LOG}  <- still empty: no tool was executed")

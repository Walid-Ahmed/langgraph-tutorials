# 00h_weather_card.py: one tool result, two audiences (Chapter 6, Listing 6.8).
# The model gets one short sentence; your code gets the full reading as the artifact.
# No API key needed (the tool call is written by hand); needs internet access.
# Run from the repository root:
#   python "6-Agents/00h_weather_card.py"

from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from weather_tools import fetch_weather


@tool(response_format="content_and_artifact")
def get_weather_card(city: str) -> tuple[str, dict]:
    """Get the current weather in a city, e.g. 'Tokyo'."""
    weather = fetch_weather(city)
    if weather is None:
        return f"No city called '{city}' was found.", {}
    text = f"{weather['city']}: {weather['sky']}, {weather['temperature']}{weather['unit']}"
    return text, weather          # (content for the model, artifact for your code)


builder = StateGraph(MessagesState)               # a graph with one node that runs the tool
builder.add_node("tools", ToolNode([get_weather_card]))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
graph = builder.compile()

call = {"name": "get_weather_card", "args": {"city": "Tokyo"}, "id": "call_1"}   # written by hand
initial_state = {"messages": [AIMessage(content="", tool_calls=[call])]}
tool_message = graph.invoke(initial_state)["messages"][-1]

print("content (the model reads this):")
print("  ", tool_message.content)
print("artifact (only your code sees this):")
print("  ", tool_message.artifact)

# Your code uses the artifact to draw a weather card; the model never sees these numbers.
weather = tool_message.artifact
umbrella = "take an umbrella" if "rain" in weather["sky"] or "drizzle" in weather["sky"] else "no umbrella"
print(f"\n+-- {weather['city']}, {weather['country']} --+")
print(f"| {weather['temperature']}{weather['unit']}  {weather['sky']}")
print(f"| humidity {weather['humidity']}%  wind {weather['wind_kmh']} km/h")
print(f"| {umbrella}")

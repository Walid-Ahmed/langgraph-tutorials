# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex6_5_weather_and_picture.py"
#
# Exercise 6.5 — Where one round isn't enough (Appendix B)
#
# What it shows: a request whose second step needs the first step's result.
# draw_city needs the weather, but in one round the model must ask for both
# tools at once, before it has seen any weather. draw_city is a stand-in: it
# only returns the picture prompt (Chapter 7 draws a real image).
# Needs OPENAI_API_KEY in the repository-root .env file and internet access.

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "6-Agents"))
from weather_tools import get_weather  # noqa: E402

load_dotenv()


@tool
def draw_city(city: str, weather: str) -> str:
    """Draw a pop-art picture of a city in its current weather.

    Pass the weather exactly as get_weather returned it.
    """
    return f"[picture prompt] A pop-art picture of {city}, weather: {weather}"


tools = [get_weather, draw_city]
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools(tools)


def call_llm(state: MessagesState) -> dict:
    return {"messages": [llm_with_tools.invoke(state["messages"])]}


def answer(state: MessagesState) -> dict:
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("llm", call_llm)
builder.add_node("tools", ToolNode(tools))
builder.add_node("answer", answer)
builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", tools_condition)
builder.add_edge("tools", "answer")          # one round: no way back to the model with tools
builder.add_edge("answer", END)
graph = builder.compile()

question = "What's the weather in Toronto right now? Also draw me a picture of it."
initial_state = {"messages": [HumanMessage(question)]}
result = graph.invoke(initial_state)

for message in result["messages"]:
    calls = [f"{c['name']}({c['args']})" for c in getattr(message, "tool_calls", [])]
    print(f"{message.type:6} {calls or message.content!r}")

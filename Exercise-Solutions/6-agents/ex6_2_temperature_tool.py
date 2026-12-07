# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex6_2_temperature_tool.py"
#
# Exercise 6.2 — A second kind of tool (Appendix B, Listing B.20)
#
# What it shows: the model chooses a tool by its description. Listing 6.5's
# one-round graph gets a third tool, celsius_to_fahrenheit, which needs no
# internet. Given a temperature in the question, the model converts it with
# the new tool instead of looking up the weather or doing the sum itself.
# Needs OPENAI_API_KEY in the repository-root .env file.

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "6-Agents"))
from weather_tools import get_local_time, get_weather  # noqa: E402

load_dotenv()


@tool
def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert a temperature from Celsius to Fahrenheit, e.g. 14 -> 57.2.

    Use it whenever the user gives a temperature in Celsius and wants Fahrenheit.
    """
    return round(celsius * 9 / 5 + 32, 1)


tools = [get_weather, get_local_time, celsius_to_fahrenheit]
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
builder.add_edge("tools", "answer")
builder.add_edge("answer", END)
graph = builder.compile()

question = "My sister says it's 14 °C in Tokyo. What is that in Fahrenheit?"
initial_state = {"messages": [HumanMessage(question)]}
result = graph.invoke(initial_state)

for message in result["messages"]:
    calls = [f"{c['name']}({c['args']})" for c in getattr(message, "tool_calls", [])]
    print(f"{message.type:6} {calls or message.content!r}")

# 11_parallel_subgraphs.py: one question, two agents in parallel, one combiner (Chapter 8, Listing 8.7).
# A weather agent and a budget agent each write their own field of the parent state; combine reads both.
# Needs OPENAI_API_KEY in .env. TRIP_SAMPLE_WEATHER=1 uses a fixed forecast. Run from the repository root:
#   python "6-Agents/11_parallel_subgraphs.py"

import sys
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

load_dotenv()
sys.path.append(str(Path(__file__).resolve().parent))      # so `import trip_tools` works
from trip_tools import BUDGET_TOOLS, WEATHER_TOOLS  # noqa: E402

weather_agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=WEATHER_TOOLS,
    system_prompt=("You are a weather specialist. Report only the weather for the "
                   "trip in the question, in at most three sentences. "
                   "Always use your tool; never guess a forecast."),
)
budget_agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=BUDGET_TOOLS,
    system_prompt=("You are a travel budget specialist. Report only the cost of the "
                   "trip in the question: look up each price, add them with add_costs, "
                   "and give the total in at most three sentences."),
)
combiner_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)    # no tools: it only reads


class TripState(TypedDict):
    question: str          # set by the caller; both agents read it
    weather_report: str    # written only by weather_node
    budget_report: str     # written only by budget_node
    final_answer: str      # written only by combine_node


def tools_used(messages: list) -> list[str]:
    """The names of the tools that actually ran, in order, without repeats."""
    return list(dict.fromkeys(m.name for m in messages if isinstance(m, ToolMessage)))


def weather_node(state: TripState) -> dict:
    agent_input = {"messages": [HumanMessage(state["question"])]}   # parent -> subgraph
    result = weather_agent.invoke(agent_input)
    print("Weather agent tools:", tools_used(result["messages"]))
    return {"weather_report": result["messages"][-1].content}       # subgraph -> parent


def budget_node(state: TripState) -> dict:
    agent_input = {"messages": [HumanMessage(state["question"])]}
    result = budget_agent.invoke(agent_input)
    print("Budget agent tools:", tools_used(result["messages"]))
    return {"budget_report": result["messages"][-1].content}


def combine_node(state: TripState) -> dict:
    prompt = (f"Question:\n{state['question']}\n\n"
              f"Weather report:\n{state['weather_report']}\n\n"
              f"Budget report:\n{state['budget_report']}\n\n"
              "Give one recommendation in at most four sentences, "
              "using both reports and nothing else.")
    reply = combiner_llm.invoke(prompt)
    return {"final_answer": reply.content}


builder = StateGraph(TripState)
builder.add_node("weather", weather_node)
builder.add_node("budget", budget_node)
builder.add_node("combine", combine_node)
for agent_name in ("weather", "budget"):
    builder.add_edge(START, agent_name)        # fan-out: both get the same question
    builder.add_edge(agent_name, "combine")    # fan-in: combine waits for both
builder.add_edge("combine", END)
graph = builder.compile()

question = ("Should I visit Montreal this weekend? "
            "I would take the train from Toronto and stay one night.")
initial_state = {"question": question}
print("Question:", question, "\n")
# stream_mode="updates" shows which node wrote which field, step by step.
for update in graph.stream(initial_state, stream_mode="updates"):
    for node_name, written in update.items():
        for field, value in written.items():
            print(f"\n[{node_name}] wrote {field}:\n{value}")

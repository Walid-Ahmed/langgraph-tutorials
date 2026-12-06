# 11b_subagents.py: a main agent whose two tools are the weather agent and the budget agent (Chapter 8, Listing 8.7).
# Each specialist is wrapped as a tool, a subagent; the main agent's model decides which ones a question needs.
# Needs OPENAI_API_KEY in .env. TRIP_SAMPLE_WEATHER=1 uses a fixed forecast. Run from the repository root:
#   python "6-Agents/11b_subagents.py"

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, ToolMessage

load_dotenv()
sys.path.append(str(Path(__file__).resolve().parent))      # so `import trip_tools` works
from trip_tools import BUDGET_TOOLS, WEATHER_TOOLS  # noqa: E402

# The same two specialists as Listing 8.6.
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


# Subagent 1: the weather agent, wrapped as a tool. The docstring is what the main agent
# reads to decide when to call it.
@tool
def ask_weather_agent(question: str) -> str:
    """Ask the weather specialist about the weather for a trip to a city."""
    agent_input = {"messages": [HumanMessage(question)]}    # question -> its first message
    result = weather_agent.invoke(agent_input)              # runs its whole loop
    return result["messages"][-1].content                   # only its final answer goes back


# Subagent 2: the budget agent, wrapped the same way.
@tool
def ask_budget_agent(question: str) -> str:
    """Ask the budget specialist what the train and hotel for a trip will cost."""
    agent_input = {"messages": [HumanMessage(question)]}
    result = budget_agent.invoke(agent_input)
    return result["messages"][-1].content


# The main agent: an ordinary create_agent whose tools happen to be agents.
main_agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=[ask_weather_agent, ask_budget_agent],
    system_prompt=("You help people plan weekend trips. Ask your specialists only for "
                   "what the question needs, then answer in at most three sentences."),
)

questions = [
    "Should I visit Montreal this weekend? I would take the train from Toronto and stay one night.",
    "How much would a train from Toronto to Ottawa and one hotel night cost?",
]
for question in questions:
    initial_state = {"messages": [HumanMessage(question)]}
    result = main_agent.invoke(initial_state)
    # The main agent's own messages: which subagents ran shows up as ToolMessages.
    called = [m.name for m in result["messages"] if isinstance(m, ToolMessage)]
    print("Question:", question)
    print("Subagents called:", called)
    print("Answer:", result["messages"][-1].content, "\n")

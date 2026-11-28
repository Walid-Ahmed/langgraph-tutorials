# 03_prebuilt_react_agent.py: the whole agent loop in one create_agent call (Chapter 7).
# Runs the arithmetic agent, prints the messages it returns, then the graph create_agent built.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/03_prebuilt_react_agent.py"

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool

load_dotenv()


@tool
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b


agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=[add, multiply],
    system_prompt="You are an arithmetic assistant. "
                  "Always use the provided tools for calculations.",
)

initial_state = {"messages": [HumanMessage("Add 3 and 4, then multiply the result by 2.")]}
result = agent.invoke(initial_state)

print(type(result).__name__, list(result.keys()))
for i, msg in enumerate(result["messages"]):
    names = [c["name"] for c in getattr(msg, "tool_calls", [])]
    print(f"[{i}] {type(msg).__name__:12} content={msg.content!r:32} tool_calls={names}")

graph_view = agent.get_graph()             # the loop create_agent built for you
print(list(graph_view.nodes))
print([(e.source, e.target) for e in graph_view.edges])

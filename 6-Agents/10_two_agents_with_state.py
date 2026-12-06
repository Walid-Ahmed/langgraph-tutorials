# 10_two_agents_with_state.py: the same two agents as nodes of an outer graph (Chapter 8, Listing 8.4).
# START -> analyst -> writer -> END. Each node runs one agent and writes one field of the state.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/10_two_agents_with_state.py"

from typing import TypedDict

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph

load_dotenv()


@tool
def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b


@tool
def subtract(a: float, b: float) -> float:
    """Subtract b from a."""
    return a - b


@tool
def word_count(text: str) -> int:
    """Count the words in text."""
    return len(text.split())


def tools_used(messages: list) -> list[str]:
    """The names of the tools that actually ran, in order, without repeats."""
    return list(dict.fromkeys(m.name for m in messages if isinstance(m, ToolMessage)))


analyst = create_agent(
    model="openai:gpt-4o-mini",
    tools=[multiply, subtract],
    system_prompt=("You are a financial analyst. Calculate revenue and profit. "
                   "Always use the provided tools for arithmetic."),
)
writer = create_agent(
    model="openai:gpt-4o-mini",
    tools=[word_count],
    system_prompt=("You are a report writer. Turn the supplied analysis into a clear "
                   "report of at most 80 words. Use word_count to verify the length."),
)


class State(TypedDict):
    request: str
    analysis: str       # written by the analyst node
    report: str         # written by the writer node


def analyst_node(state: State) -> dict:
    agent_input = {"messages": [HumanMessage(state["request"])]}
    result = analyst.invoke(agent_input)
    print("Analyst tools:", tools_used(result["messages"]))
    return {"analysis": result["messages"][-1].content}          # a partial update


def writer_node(state: State) -> dict:
    prompt = (f"Original request:\n{state['request']}\n\n"
              f"Analysis from the analyst:\n{state['analysis']}\n\n"
              "Write the final report.")
    agent_input = {"messages": [HumanMessage(prompt)]}
    result = writer.invoke(agent_input)
    print("Writer tools:", tools_used(result["messages"]))
    return {"report": result["messages"][-1].content}


builder = StateGraph(State)
builder.add_node("analyst", analyst_node)
builder.add_node("writer", writer_node)
builder.add_edge(START, "analyst")
builder.add_edge("analyst", "writer")      # the handoff is now an edge
builder.add_edge("writer", END)
graph = builder.compile()

initial_state = {
    "request": "We sold 120 units at $25 each. Total costs were $1,800. Analyze the financial results.",
    "analysis": "",
    "report": "",
}
result = graph.invoke(initial_state)
print("\n=== ANALYSIS ===")
print(result["analysis"])
print("\n=== FINAL REPORT ===")
print(result["report"])

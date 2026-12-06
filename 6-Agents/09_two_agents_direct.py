# 09_two_agents_direct.py: two agents connected by a Python variable (Chapter 8, Exercise 8.6).
# The analyst runs first; its last message is pasted into the writer's prompt. No outer graph.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/09_two_agents_direct.py"

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool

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

request = "We sold 120 units at $25 each. Total costs were $1,800. Analyze the financial results."
analyst_input = {"messages": [HumanMessage(request)]}
analyst_result = analyst.invoke(analyst_input)
analysis = analyst_result["messages"][-1].content      # the analyst's final answer, as a string
print("=== AGENT 1: ANALYST ===")
print("Tools:", tools_used(analyst_result["messages"]))
print(analysis)

writer_prompt = f"The first agent produced this analysis:\n\n{analysis}\n\nWrite the final report."
writer_input = {"messages": [HumanMessage(writer_prompt)]}   # ...pasted into the writer's prompt
writer_result = writer.invoke(writer_input)
report = writer_result["messages"][-1].content
print("\n=== AGENT 2: WRITER ===")
print("Tools:", tools_used(writer_result["messages"]))
print(report)

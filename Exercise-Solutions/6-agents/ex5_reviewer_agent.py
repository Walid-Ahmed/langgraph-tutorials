# ex5_reviewer_agent.py: a third agent that can send the report back to the writer (Chapter 8, Exercise 8.2; Appendix B, Listing B.25).
# Listing 8.4's analyst -> writer line, plus a reviewer node. The reviewer returns a Command:
# back to the writer with its critique, at most MAX_REVISIONS times, or on to END.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex5_reviewer_agent.py"

from typing import Literal, TypedDict

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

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

MAX_REVISIONS = 2

reviewer = create_agent(
    model="openai:gpt-4o-mini",
    tools=[word_count],
    system_prompt=("You review financial reports. Use word_count. Reply with PASS if the "
                   "report is under 80 words and mentions revenue, costs and profit; "
                   "otherwise reply FAIL: followed by what to fix."),
    )


class State(TypedDict):
    request: str
    analysis: str
    report: str
    review: str
    revisions: int


def analyst_node(state: State) -> dict:
    agent_input = {"messages": [HumanMessage(state["request"])]}
    result = analyst.invoke(agent_input)
    return {"analysis": result["messages"][-1].content}


def writer_node(state: State) -> dict:
    prompt = (f"Original request:\n{state['request']}\n\n"
              f"Analysis:\n{state['analysis']}\n\n")
    if state.get("review", "").startswith("FAIL"):
        prompt += f"Your previous report:\n{state['report']}\n\nFix this: {state['review']}\n"
    agent_input = {"messages": [HumanMessage(prompt + "Write the final report.")]}
    result = writer.invoke(agent_input)
    return {"report": result["messages"][-1].content}


def reviewer_node(state: State) -> Command[Literal["writer", "__end__"]]:
    agent_input = {"messages": [HumanMessage(state["report"])]}
    result = reviewer.invoke(agent_input)
    verdict = result["messages"][-1].content
    if verdict.startswith("FAIL") and state["revisions"] < MAX_REVISIONS:
        return Command(update={"review": verdict, "revisions": state["revisions"] + 1},
                       goto="writer")                       # send the work back
    return Command(update={"review": verdict}, goto=END)


builder = StateGraph(State)
builder.add_node("analyst", analyst_node)
builder.add_node("writer", writer_node)
builder.add_edge(START, "analyst")
builder.add_edge("analyst", "writer")
builder.add_node("reviewer", reviewer_node)
builder.add_edge("writer", "reviewer")                      # was: writer -> END
# no edge out of reviewer: its Command decides
graph = builder.compile()

initial_state = {
    "request": "We sold 120 units at $25 each. Total costs were $1,800. Analyze the financial results.",
    "analysis": "", "report": "", "review": "", "revisions": 0,
}
result = graph.invoke(initial_state)
print("=== FINAL REPORT ===")
print(result["report"])
print(f"\nReview: {result['review']}")
print(f"Revisions: {result['revisions']}")

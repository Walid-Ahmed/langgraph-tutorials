# ex2_iteration_cap.py: an agent loop with an iteration cap in state (Chapter 7, Listing 7.7).
# The tool always asks for more, so only the counter in should_use_tools ends the run.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex2_iteration_cap.py"

from typing import Annotated

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict

load_dotenv()


@tool
def always_needs_more(query: str) -> str:
    """A tool that always asks the model to dig deeper (for testing the cap)."""
    return f"Interesting point about '{query}'. Please search for more details."


tools = [always_needs_more]
llm = ChatOpenAI(model="gpt-4o", temperature=0)
llm_with_tools = llm.bind_tools(tools)


class AgentState(TypedDict):                      # Listing 7.7's state plus one counter
    messages: Annotated[list, add_messages]
    iteration_count: int


def call_llm(state: AgentState) -> dict:
    iteration = state["iteration_count"] + 1
    print(f"Iteration {iteration}")
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response], "iteration_count": iteration}


def should_use_tools(state: AgentState) -> str:
    if state["iteration_count"] >= 5:                 # the guarantee
        print("Iteration cap reached — stopping.")
        return END
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else END   # the model's choice


builder = StateGraph(AgentState)
builder.add_node("llm", call_llm)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", should_use_tools, ["tools", END])
builder.add_edge("tools", "llm")
agent = builder.compile()

initial_state = {"messages": [HumanMessage("Tell me everything about AI agents.")],
                 "iteration_count": 0}
result = agent.invoke(initial_state)
print(f"\nFinal iteration_count: {result['iteration_count']}")

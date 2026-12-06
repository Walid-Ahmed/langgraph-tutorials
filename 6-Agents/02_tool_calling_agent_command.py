# 02_tool_calling_agent_command.py: the agent loop routed with Command (Chapter 7 extra, not printed; Command is taught in Chapter 4, §4.2).
# The LLM node returns Command(update=..., goto=...), so there's no router and no conditional edge.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/02_tool_calling_agent_command.py"

from typing import Literal

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command

load_dotenv()


@tool
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b


tools = [add, multiply]
# One tool call per turn, as in Listing 7.1, so each lap waits for the last result.
model = ChatOpenAI(model="gpt-4o-mini", temperature=0).bind_tools(tools, parallel_tool_calls=False)


def call_model(state: MessagesState) -> Command[Literal["tools", "__end__"]]:
    # *state["messages"] unpacks the list, so the model gets one flat list: system prompt, then history.
    response = model.invoke([SystemMessage("You are an arithmetic assistant. "
                                           "Use the provided tools for calculations."),
                             *state["messages"]])
    next_node = "tools" if response.tool_calls else END
    return Command(
        update={"messages": [response]},    # the state update...
        goto=next_node,                     # ...and the next hop, together
    )


builder = StateGraph(MessagesState)
builder.add_node("llm", call_model)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "llm")
builder.add_edge("tools", "llm")            # the back edge stays; no conditional edge
graph = builder.compile()

initial_state = {"messages": [HumanMessage("Add 3 and 4, then multiply the result by 2.")]}
result = graph.invoke(initial_state)
for message in result["messages"]:
    message.pretty_print()

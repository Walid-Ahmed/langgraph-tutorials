# ex4_give_up_node.py: the capped agent loop ends in a node that writes a real reply (Chapter 7, Exercise 7.2; Appendix B, Listing B.22).
# Listing 7.5's loop, but the cap routes to give_up, which asks a model WITHOUT tools to
# summarize what was found, so the user gets an answer instead of a dangling tool call.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex4_give_up_node.py"

from typing import Annotated

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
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


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    iteration_count: int


def call_llm(state: AgentState) -> dict:
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response], "iteration_count": state["iteration_count"] + 1}


def should_use_tools(state: AgentState) -> str:
    if state["iteration_count"] >= 5:
        return "give_up"
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else END


def give_up(state: AgentState) -> dict:
    findings = [m.content for m in state["messages"] if isinstance(m, ToolMessage)]
    summary = llm.invoke(                       # plain llm, NO tools bound
        "You ran out of steps. In two sentences, tell the user what you found so far "
        f"and what is still missing. Tool results: {findings}").content
    return {"messages": [AIMessage(summary)]}


builder = StateGraph(AgentState)
builder.add_node("llm", call_llm)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "llm")
builder.add_edge("tools", "llm")
builder.add_node("give_up", give_up)
builder.add_conditional_edges("llm", should_use_tools, ["tools", "give_up", END])
builder.add_edge("give_up", END)
agent = builder.compile()

initial_state = {"messages": [HumanMessage("Tell me everything about AI agents.")],
                 "iteration_count": 0}
result = agent.invoke(initial_state)
print(f"iteration_count: {result['iteration_count']}")
print("Final reply:", result["messages"][-1].content)

# 00_tool_calling_agent_simple.py: an agent loop built by hand (Chapters 6 and 7).
# Three arithmetic tools, a hand-written tool node, and a back edge from the tools to the model.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/00_tool_calling_agent_simple.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph

load_dotenv()


@tool
def add(a: int, b: int) -> int:
    """Add a and b."""
    return a + b


@tool
def multiply(a: int, b: int) -> int:
    """Multiply a and b."""
    return a * b


@tool
def divide(a: int, b: int) -> float:
    """Divide a by b."""
    return a / b


tools = [add, multiply, divide]
llm = ChatOpenAI(model="gpt-4o", temperature=0)
# parallel_tool_calls=False: one tool call per model turn, so the model sees
# each result before it asks for the next one (see §7.2).
llm_with_tools = llm.bind_tools(tools, parallel_tool_calls=False)
tools_by_name = {t.name: t for t in tools}     # {"add": add, "multiply": multiply, ...}


def llm_call(state: MessagesState):
    """The model decides: request a tool, or answer."""
    return {"messages": [llm_with_tools.invoke(
        [SystemMessage("You are a helpful assistant tasked with performing "
                       "arithmetic on a set of inputs.")]
        + state["messages"]
    )]}


def tool_node(state: MessagesState):
    """Run every tool the model requested; wrap each result in a ToolMessage."""
    result = []
    last_message = state["messages"][-1]
    # getattr(..., []) gives an empty list if the message has no tool_calls attribute
    for tool_call in getattr(last_message, "tool_calls", []):
        t = tools_by_name[tool_call["name"]]
        observation = t.invoke(tool_call["args"])
        result.append(ToolMessage(content=str(observation),
                                  tool_call_id=tool_call["id"]))
    return {"messages": result}


def should_continue(state: MessagesState) -> str:
    """Route to the tools if the model requested any, otherwise end."""
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tool_node"
    return END


builder = StateGraph(MessagesState)
builder.add_node("llm_call", llm_call)
builder.add_node("tool_node", tool_node)
builder.add_edge(START, "llm_call")
builder.add_conditional_edges("llm_call", should_continue, ["tool_node", END])
builder.add_edge("tool_node", "llm_call")         # the back edge
agent = builder.compile()

initial_state = {"messages": [HumanMessage("Add 3 and 4. Then multiply the result by 2.")]}
result = agent.invoke(initial_state)
for message in result["messages"]:
    message.pretty_print()

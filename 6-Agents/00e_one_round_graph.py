# 00e_one_round_graph.py: one round of tools in a graph (Chapter 6, Listing 6.6).
# ToolNode runs whatever the model asks for; tools_condition skips it when no tool is needed.
# Needs OPENAI_API_KEY in .env and internet access. Run from the repository root:
#   python "6-Agents/00e_one_round_graph.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from weather_tools import get_local_time, get_weather

load_dotenv()

tools = [get_weather, get_local_time]
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools(tools)


def call_llm(state: MessagesState) -> dict:
    """Ask for tools, or answer directly."""
    return {"messages": [llm_with_tools.invoke(state["messages"])]}


def answer(state: MessagesState) -> dict:
    """No tools bound here, so after one round the model can only answer."""
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("llm", call_llm)
builder.add_node("tools", ToolNode(tools))
builder.add_node("answer", answer)
builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", tools_condition)   # "tools" or END
builder.add_edge("tools", "answer")                     # forward only: one round
builder.add_edge("answer", END)
graph = builder.compile()

questions = ["I'm calling my sister in Tokyo tonight. Is it a good time, "
             "and does she need an umbrella?",
             "What can you help me with?"]

for question in questions:
    initial_state = {"messages": [HumanMessage(question)]}
    result = graph.invoke(initial_state)
    path = " -> ".join(m.type for m in result["messages"])   # e.g. "human -> ai -> tool -> ai"
    print(f"Q: {question}")
    print(f"  messages: {path}")
    print(f"  A: {result['messages'][-1].content}\n")

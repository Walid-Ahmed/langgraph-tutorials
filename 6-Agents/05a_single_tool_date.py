# 05a_single_tool_date.py: one tool, one round (Chapter 6, Listing 6.7).
# The model asks for get_today only when a question needs it; a plain model writes the answer.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/05a_single_tool_date.py"

from datetime import date

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()


@tool
def get_today() -> str:
    """Return today's weekday and date, e.g. 'Wednesday, 30 September 2026'.

    Use it whenever the user asks what day or date it is today.
    """
    return date.today().strftime("%A, %d %B %Y")   # a str, as the signature promises


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools([get_today])       # the model may now REQUEST get_today


def call_llm(state: MessagesState) -> dict:
    """Request the tool, or answer directly."""
    return {"messages": [llm_with_tools.invoke(state["messages"])]}


def answer(state: MessagesState) -> dict:
    """No tools bound here, so after one round the model can only answer."""
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("llm", call_llm)
builder.add_node("tools", ToolNode([get_today]))
builder.add_node("answer", answer)
builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", tools_condition)   # "tools" or END
builder.add_edge("tools", "answer")                     # forward only: one round
builder.add_edge("answer", END)
graph = builder.compile()

for question in ["What day of the week is it today?", "What is the capital of Japan?"]:
    initial_state = {"messages": [HumanMessage(question)]}
    result = graph.invoke(initial_state)
    path = " -> ".join(m.type for m in result["messages"])   # e.g. "human -> ai -> tool -> ai"
    print(f"Q: {question}")
    print(f"  messages: {path}")
    print(f"  A: {result['messages'][-1].content}")

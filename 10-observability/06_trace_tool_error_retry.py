# 06_trace_tool_error_retry.py: a tool error and the model's retry, traced in LangSmith (Chapter 13, Listing 13.7).
# The model asks for "Cairo, Egypt", the tool only knows "Cairo" and raises an error. ToolNode turns the
# error into a ToolMessage with status="error", the loop sends it back to the model, and the model calls
# the tool again with a corrected argument. The trace shows the failed tool run and the retry.
# Needs OPENAI_API_KEY, LANGSMITH_TRACING=true, LANGSMITH_API_KEY and LANGSMITH_PROJECT in .env. Run from 10-observability/:
#   python 06_trace_tool_error_retry.py

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()

# Stand-in for a weather service: today's readings in Celsius for three cities.
READINGS = {"Cairo": 25.0, "Oslo": -3.0, "Tokyo": 9.0}


@tool
def get_temperature(city: str) -> float:
    """Get today's temperature in Celsius for a city."""
    if city not in READINGS:
        raise ValueError(f"No reading for {city!r}. Known cities: {', '.join(READINGS)}.")
    return READINGS[city]


@tool
def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert a temperature from Celsius to Fahrenheit."""
    return celsius * 9 / 5 + 32


tools = [get_temperature, celsius_to_fahrenheit]
llm_with_tools = ChatOpenAI(model="gpt-4o-mini", temperature=0).bind_tools(tools)


def call_model(state: MessagesState):
    return {"messages": [llm_with_tools.invoke(state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("model", call_model)
# handle_tool_errors=ValueError: a ValueError raised by a tool becomes a ToolMessage
# with status="error" that goes back to the model, instead of crashing the run.
builder.add_node("tools", ToolNode(tools, handle_tool_errors=ValueError))
builder.add_edge(START, "model")
builder.add_conditional_edges("model", tools_condition)    # tool calls -> "tools", none -> END
builder.add_edge("tools", "model")                          # the loop that makes a retry possible
graph = builder.compile()

question = "What's the temperature in Cairo, Egypt today, in Fahrenheit?"
initial_state = {"messages": [HumanMessage(question)]}
run_config = {"run_name": "Celsius tool error and retry", "recursion_limit": 10}
result = graph.invoke(initial_state, config=run_config)

# Print the conversation: each tool call the model made and each tool result, with its status.
for message in result["messages"][1:]:
    if isinstance(message, AIMessage) and message.tool_calls:
        for call in message.tool_calls:
            print(f"model asks:  {call['name']}({call['args']})")
    elif isinstance(message, ToolMessage):
        print(f"tool result: status={message.status!r} content={message.content!r}")
    else:
        print(f"model says:  {message.content}")

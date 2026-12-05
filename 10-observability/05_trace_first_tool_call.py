# 05_trace_first_tool_call.py: Chapter 6's Celsius tool call, traced in LangSmith (Chapter 13, Listing 13.6).
# The same three steps as Listing 6.1. @traceable gathers them into one trace with three runs inside:
# the model asking for the tool, the tool running, and the model answering.
# Needs OPENAI_API_KEY, LANGSMITH_TRACING=true, LANGSMITH_API_KEY and LANGSMITH_PROJECT in .env. Run from 10-observability/:
#   python 05_trace_first_tool_call.py

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langsmith import traceable

load_dotenv()


@tool
def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert a temperature from Celsius to Fahrenheit."""
    return celsius * 9 / 5 + 32


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools([celsius_to_fahrenheit])


# Without this decorator the three steps would land in LangSmith as three
# separate traces. With it, they are three runs inside one trace.
@traceable(name="Celsius tool call")
def ask_with_tool(question: str) -> str:
    messages = [HumanMessage(question)]

    request = llm_with_tools.invoke(messages)        # run 1: the model asks for the tool
    messages.append(request)

    call = request.tool_calls[0]
    result = celsius_to_fahrenheit.invoke(call)      # run 2: our code runs the tool
    messages.append(result)

    answer = llm_with_tools.invoke(messages)         # run 3: the model answers
    return answer.content


question = "It's 25 °C in Cairo today. What is that in Fahrenheit?"
final_answer = ask_with_tool(question)
print(final_answer)

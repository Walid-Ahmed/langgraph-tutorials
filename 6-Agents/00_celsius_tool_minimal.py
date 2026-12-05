# 00_celsius_tool_minimal.py: the smallest complete tool call (Chapter 6, Listing 6.1).
# One tool, one question: the model asks for the tool, our code runs it, the model answers.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/00_celsius_tool_minimal.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

load_dotenv()


@tool
def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert a temperature from Celsius to Fahrenheit."""
    return celsius * 9 / 5 + 32


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools([celsius_to_fahrenheit])     # the model may now ask for it

question = "It's 25 °C in Cairo today. What is that in Fahrenheit?"
messages = [HumanMessage(question)]

# 1. The model asks for the tool (it doesn't run it).
request = llm_with_tools.invoke(messages)
messages.append(request)
call = request.tool_calls[0]
print("1. The model asks for:", call["name"], call["args"])

# 2. Our code runs the tool and keeps the result.
result = celsius_to_fahrenheit.invoke(call)
messages.append(result)
print("2. Our code ran it and got:", result.content)

# 3. The model reads the result and answers.
answer = llm_with_tools.invoke(messages)
print("3. The model answers:", answer.content)

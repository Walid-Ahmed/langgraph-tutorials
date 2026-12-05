# 00e1_add_then_subtract.py: when parallel tool calls help and when they don't (Chapter 6, Listing 6.7).
# "Add 3 and 4, then subtract 2 from the result": the second step needs the first one's answer.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/00e1_add_then_subtract.py"

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

load_dotenv()


@tool
def add(a: int, b: int) -> int:
    """Add a and b."""
    return a + b


@tool
def subtract(a: int, b: int) -> int:
    """Subtract b from a."""
    return a - b


@tool
def multiply(a: int, b: int) -> int:
    """Multiply a and b."""
    return a * b


tools = [add, subtract, multiply]
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
question = "Add 3 and 4, then subtract 2 from the result."

for parallel in [True, False]:
    llm_with_tools = llm.bind_tools(tools, parallel_tool_calls=parallel)
    reply = llm_with_tools.invoke(question)          # only the first reply: nothing runs
    calls = [f"{call['name']}({call['args']})" for call in reply.tool_calls]
    print(f"parallel_tool_calls={parallel}: {', '.join(calls)}")

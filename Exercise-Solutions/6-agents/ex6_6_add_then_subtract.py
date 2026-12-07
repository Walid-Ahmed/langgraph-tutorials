# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex6_6_add_then_subtract.py"
#
# Exercise 6.6 — When one step needs another's answer (Appendix B, Listing B.21)
#
# What it shows: "Add 3 and 4, then subtract 2 from the result" has two steps,
# and the second needs the first one's answer. With parallel_tool_calls=True the
# model asks for add AND a subtraction in its first reply, guessing the number it
# doesn't have yet; with False it asks for add(3, 4) alone and waits. Only the
# first reply is printed; no tool runs. Needs OPENAI_API_KEY in the
# repository-root .env file.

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

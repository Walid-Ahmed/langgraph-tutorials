# 07_agent_call_limits.py: two built-in limits on a runaway create_agent agent (Chapter 7).
# The tool never finishes, so only ModelCallLimitMiddleware or ToolCallLimitMiddleware stops the run.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/07_agent_call_limits.py"

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool

load_dotenv()


@tool
def check_status() -> str:
    """Check whether the nightly backup job has finished."""
    return "Still pending. Check again."          # never finishes: a runaway loop on purpose


REQUEST = "Keep checking the backup status, one check at a time, until it says done."


def run(label, middleware):
    agent = create_agent(model="openai:gpt-4o-mini", tools=[check_status],
                         middleware=[middleware])   # the only difference between the runs
    initial_state = {"messages": [HumanMessage(REQUEST)]}
    result = agent.invoke(initial_state)
    ran = sum(1 for m in result["messages"]
              if isinstance(m, ToolMessage) and m.status != "error")
    print(f"{label}: check_status ran {ran} time(s)")
    print(f"  last message: {result['messages'][-1].content}")


run("Model-call limit (3)", ModelCallLimitMiddleware(run_limit=3))
run("Tool-call limit (2)",
    ToolCallLimitMiddleware(tool_name="check_status", run_limit=2, exit_behavior="end"))

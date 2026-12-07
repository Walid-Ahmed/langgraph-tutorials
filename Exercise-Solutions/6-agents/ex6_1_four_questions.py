# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex6_1_four_questions.py"
#
# Exercise 6.1 — Four questions, no tools run (Appendix B, Listing B.19)
#
# What it shows: with tools bound, the model replies with tool_calls and nothing
# executes them. It picks tools from their descriptions, asks for two at once
# when the jobs are independent, sends units='imperial' only when asked, and
# answers in plain text when no tool fits. Needs OPENAI_API_KEY in the
# repository-root .env file and no internet for the tools (none of them run).

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "6-Agents"))
from weather_tools import get_local_time, get_weather  # noqa: E402

load_dotenv()

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools([get_weather, get_local_time])   # the model may now ASK for them

questions = ["What's the weather in Paris right now?",
             "I'm calling my sister in Tokyo tonight. Is it a good time, "
             "and does she need an umbrella?",
             "How hot is it in Phoenix? Give me Fahrenheit.",
             "What's the capital of Japan?"]

for number, question in enumerate(questions, start=1):
    reply = llm_with_tools.invoke(question)      # one model call, nothing else
    print(f"\nQuestion {number}: {question}")
    print("  text:      ", repr(reply.content))
    for call in reply.tool_calls:                # printed only, never run
        print(f"  tool call:  {call['name']}({call['args']})")

# 00a_weather_first_look.py: tools bound and asked, never run (Chapter 6, Listing 6.2).
# The weather assistant's model replies with tool_calls, and nothing executes them.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "6-Agents/00a_weather_first_look.py"

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from weather_tools import get_local_time, get_weather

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

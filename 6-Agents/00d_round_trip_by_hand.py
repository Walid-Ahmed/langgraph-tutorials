# 00d_round_trip_by_hand.py: one tool round trip, done by hand (Chapter 6, Listing 6.4).
# The model asks for get_weather, our code runs it, the result goes back, and the model answers.
# Needs OPENAI_API_KEY in .env and internet access. Run from the repository root:
#   python "6-Agents/00d_round_trip_by_hand.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from weather_tools import get_local_time, get_weather

load_dotenv()

tools_by_name = {"get_weather": get_weather, "get_local_time": get_local_time}
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools([get_weather, get_local_time])

question = "Do I need a jacket in Toronto right now?"
messages = [HumanMessage(question)]

# 1. Propose: the model replies with a request, not with an answer.
proposal = llm_with_tools.invoke(messages)
messages.append(proposal)
print("1. The model asks for:", proposal.tool_calls)

# 2. Execute: our code runs every tool the model asked for.
for call in proposal.tool_calls:
    chosen_tool = tools_by_name[call["name"]]     # find the tool by the name the model used
    tool_message = chosen_tool.invoke(call)       # pass the whole call, get a ToolMessage back
    messages.append(tool_message)
    print(f"2. Our code ran {call['name']}: {tool_message.content!r}")
    print(f"   tool_call_id={tool_message.tool_call_id!r}")

# 3. Return: the model reads the result and writes the answer.
final = llm_with_tools.invoke(messages)
print("3. The model answers:", final.content)

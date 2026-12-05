# 00f_tool_call_ids.py: parallel tool calls, paired with their results by id (Chapter 6, Listing 6.8).
# One reply asks for two tools; ToolNode runs both; tool_call_id says which result answers which.
# Needs OPENAI_API_KEY in .env and internet access. Run from the repository root:
#   python "6-Agents/00f_tool_call_ids.py"

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from weather_tools import get_local_time, get_weather

load_dotenv()

tools = [get_weather, get_local_time]
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
question = HumanMessage("Is it a good time to call Tokyo, and do they need an umbrella there?")

# The same question, with parallel calls allowed (the default) and turned off.
for parallel in [True, False]:
    reply = llm.bind_tools(tools, parallel_tool_calls=parallel).invoke([question])
    print(f"parallel_tool_calls={parallel}: {len(reply.tool_calls)} tool call(s) in one reply")

builder = StateGraph(MessagesState)               # a graph with one node that runs tools
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "tools")
builder.add_edge("tools", END)
graph = builder.compile()

reply = llm.bind_tools(tools).invoke([question])
initial_state = {"messages": [question, reply]}
results = graph.invoke(initial_state)["messages"][2:]     # the ToolMessages come after the reply

requests_by_id = {call["id"]: call for call in reply.tool_calls}
print("\nEach result paired with the request it answers:")
for tool_message in results:
    call = requests_by_id[tool_message.tool_call_id]     # look the request up by its id
    print(f"  {tool_message.tool_call_id[-6:]}: {call['name']}({call['args']})")
    print(f"          -> {tool_message.content}")

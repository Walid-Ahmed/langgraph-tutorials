# 05_two_threads.py: reuse a thread to continue it; change it to isolate (Chapter 9, Listing 9.6).
# Two support conversations share one checkpointer; each thread_id sees only its own messages.
# No API key needed: a reply that quotes your first message stands in for §9.3's chatbot.
# Run from the repository root:
#   python "7-Checkpointing/02-memory-saver/05_two_threads.py"

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph


def reply(state: MessagesState) -> dict:
    # Stands in for the model: it can only quote what this thread's history holds.
    user_messages = [m for m in state["messages"] if m.type == "human"]
    first = user_messages[0].content
    answer = f"This thread has {len(user_messages)} message(s) from you. The first was: {first!r}"
    return {"messages": [AIMessage(answer)]}


builder = StateGraph(MessagesState)
builder.add_node("reply", reply)
builder.add_edge(START, "reply")
builder.add_edge("reply", END)
graph = builder.compile(checkpointer=MemorySaver())

walid = {"configurable": {"thread_id": "walid/support-7"}}
sara  = {"configurable": {"thread_id": "sara/support-1"}}

report = {"messages": [("user", "My order is late")]}
follow_up = {"messages": [("user", "What did I just report?")]}
nosy = {"messages": [("user", "What did Walid report?")]}

report_result = graph.invoke(report, walid)
follow_up_result = graph.invoke(follow_up, walid)   # remembers
nosy_result = graph.invoke(nosy, sara)              # isolated: knows nothing

print("walid, turn 2:", follow_up_result["messages"][-1].content)
print("sara,  turn 1:", nosy_result["messages"][-1].content)

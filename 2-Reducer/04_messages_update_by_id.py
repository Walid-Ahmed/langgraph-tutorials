# 04_messages_update_by_id.py: add_messages called directly (Chapter 3, Section 3.5; not printed in the book).
# Three updates to one history: a new id appends, an existing id replaces, RemoveMessage deletes.
# No graph, no model, no API key. Run from the repository root:
#   python "2-Reducer/04_messages_update_by_id.py"

from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage
from langgraph.graph.message import add_messages

history = [
    HumanMessage("My name is Alex.", id="1"),
    AIMessage("Hello Alex.", id="2"),
]


def show(label: str, messages: list) -> None:
    print(f"{label:<9}", [(m.id, m.content) for m in messages])


# A new id: the message is appended.
appended = add_messages(history, [HumanMessage("What is RAG?", id="3")])
show("append:", appended)

# An id that already exists: the old message is replaced, not duplicated.
replaced = add_messages(history, [AIMessage("Hello, Alex! How can I help?", id="2")])
show("replace:", replaced)

# RemoveMessage with an existing id: that message is deleted.
removed = add_messages(history, [RemoveMessage(id="1")])
show("remove:", removed)

# extra_conversation_summaries.py: Extra exercise (cut from the printed Chapter 12), a second kind of memory: one summary per conversation, read by the next one.
# Adds a ("summaries", user_id) namespace and a third node, summarize, after update_memory; chat reads the profile and
# the newest summaries of the user's other conversations. No API key: scripted models, everything in RAM. Run from the repo root:
#   python Exercise-Solutions/12-ltm-chat/extra_conversation_summaries.py

from scripted import ScriptedModel  # first: puts 9-LTM_chat/ on the import path

from langchain_core.messages import SystemMessage  # noqa: E402
from langchain_core.runnables import RunnableConfig  # noqa: E402
from langgraph.graph import END, START, StateGraph  # noqa: E402
from langgraph.store.base import BaseStore  # noqa: E402

from ltm_chat import MemoryChatService, load_settings, memory, new_thread_id  # noqa: E402
from ltm_chat.graph import (  # noqa: E402
    ChatState,
    get_thread_id,
    get_user_id,
    make_update_memory_node,
)
from ltm_chat.prompts import chat_prompt  # noqa: E402

RECENT_SUMMARIES = 3

SUMMARY_PROMPT = """\
Summarize this conversation in one or two sentences, for your own use the next
time you talk to this user: what they wanted, and what was decided.
Output only the summary."""


def summaries_ns(user_id: str) -> tuple[str, str]:
    """Namespace holding one summary per conversation, keyed by thread_id."""
    return ("summaries", user_id)


def recent_summaries(store: BaseStore, user_id: str, skip_thread: str | None) -> list[str]:
    """The newest summaries of the user's *other* conversations."""
    items = store.search(summaries_ns(user_id), limit=memory.SEARCH_LIMIT)
    # This conversation's own messages are already in state; don't repeat them.
    others = [item for item in items if item.key != skip_thread]
    others.sort(key=lambda item: item.updated_at, reverse=True)
    return [item.value["summary"] for item in others[:RECENT_SUMMARIES]]


def make_chat_node(model):
    """graph.py's chat node, plus the summaries under the profile."""

    def chat(state: ChatState, config: RunnableConfig, store: BaseStore):
        user_id = get_user_id(config)
        profile = memory.get_profile_text(store, user_id)
        summaries = recent_summaries(store, user_id, skip_thread=get_thread_id(config))

        prompt = chat_prompt(profile)
        if summaries:
            bullets = "\n".join(f"- {summary}" for summary in summaries)
            prompt += f"\nYour recent conversations with this user (newest first):\n{bullets}\n"

        reply = model.invoke([SystemMessage(content=prompt), *state["messages"]])
        return {"messages": [reply]}

    return chat


def make_summarize_node(model):
    """Rewrite this conversation's summary after every turn."""

    def summarize(state: ChatState, config: RunnableConfig, store: BaseStore):
        result = model.invoke([SystemMessage(content=SUMMARY_PROMPT), *state["messages"]])
        # Keyed by thread_id: each turn replaces the summary, so it always
        # describes the conversation as it stands when the user leaves it.
        store.put(
            summaries_ns(get_user_id(config)),
            get_thread_id(config),
            {"summary": str(result.content).strip()},
        )
        return {}

    return summarize


PROFILE = "- Name: Sam\n- Project: TaskManager (Java Spring Boot)"
SUMMARY_ONE = "Sam asked how to add login to TaskManager; we chose Spring Security with a JWT filter."

chat_model = ScriptedModel(replies=[
    "Spring Security with a JWT filter is a good fit, Sam.",
    "Last time we picked Spring Security with a JWT filter for TaskManager's login.",
])
memory_model = ScriptedModel(replies=[PROFILE, "NO_UPDATE"])
summary_model = ScriptedModel(replies=[
    SUMMARY_ONE,
    "Sam asked where we left off; I reminded Sam of the JWT login plan.",
])

backends = memory.create_backends(load_settings())
builder = StateGraph(ChatState)
builder.add_node("chat", make_chat_node(chat_model))
builder.add_node("update_memory", make_update_memory_node(memory_model))
builder.add_node("summarize", make_summarize_node(summary_model))
builder.add_edge(START, "chat")
builder.add_edge("chat", "update_memory")
builder.add_edge("update_memory", "summarize")
builder.add_edge("summarize", END)
graph = builder.compile(checkpointer=backends.checkpointer, store=backends.store)
service = MemoryChatService(graph, backends)

user_id = "sam"
thread_one, thread_two = new_thread_id(), new_thread_id()
service.chat(user_id, thread_one, "I'm Sam. How should I add login to TaskManager?")
turn = service.chat(user_id, thread_two, "Where did we leave off?")

print("Reply in the new conversation:", turn.reply)
print("Its system prompt had the summary:", SUMMARY_ONE in chat_model.seen[1])
print("\nStore, namespace", summaries_ns(user_id))
for item in backends.store.search(summaries_ns(user_id)):
    print(f"  {item.key}: {item.value['summary']}")
service.close()

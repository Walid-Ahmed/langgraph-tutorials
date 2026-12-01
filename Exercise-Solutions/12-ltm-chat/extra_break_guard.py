# extra_break_guard.py: Extra exercise (cut from the printed Chapter 12), delete the NO_UPDATE guard from update_memory and watch one word replace the profile.
# Runs the two turns of 9-LTM_chat/check_memory_crosses_threads.py on a graph whose update_memory saves whatever the model says, then prints the store.
# No API key: scripted models, everything in RAM. Run from the repo root:
#   python Exercise-Solutions/12-ltm-chat/extra_break_guard.py

from scripted import ScriptedModel  # first: puts 9-LTM_chat/ on the import path

from langchain_core.messages import SystemMessage  # noqa: E402
from langchain_core.runnables import RunnableConfig  # noqa: E402
from langgraph.graph import END, START, StateGraph  # noqa: E402
from langgraph.store.base import BaseStore  # noqa: E402

from ltm_chat import MemoryChatService, load_settings, memory, new_thread_id  # noqa: E402
from ltm_chat.graph import ChatState, get_thread_id, get_user_id, make_chat_node  # noqa: E402
from ltm_chat.prompts import memory_prompt  # noqa: E402


def make_update_memory_node(model):
    """graph.py's make_update_memory_node with the two-line guard deleted."""

    def update_memory(state: ChatState, config: RunnableConfig, store: BaseStore):
        user_id = get_user_id(config)
        current = memory.get_profile_text(store, user_id)

        system = SystemMessage(content=memory_prompt(current))
        result = model.invoke([system, *state["messages"]])
        new_text = str(result.content).strip()

        # The guard used to be here.
        memory.save_profile(store, user_id, new_text, thread_id=get_thread_id(config))
        return {"memory_updated": True}

    return update_memory


PROFILE = "- Name: Evgeny\n- Role: Software engineer\n- Project: TaskManager (Java Spring Boot)"

chat_model = ScriptedModel(replies=[
    "Hi Evgeny! Happy to help with TaskManager.",
    "Sure, Evgeny! Since TaskManager is a Spring Boot app, add spring-boot-starter-security.",
])
memory_model = ScriptedModel(replies=[PROFILE, "NO_UPDATE"])

backends = memory.create_backends(load_settings())
builder = StateGraph(ChatState)
builder.add_node("chat", make_chat_node(chat_model))
builder.add_node("update_memory", make_update_memory_node(memory_model))
builder.add_edge(START, "chat")
builder.add_edge("chat", "update_memory")
builder.add_edge("update_memory", END)
graph = builder.compile(checkpointer=backends.checkpointer, store=backends.store)
service = MemoryChatService(graph, backends)

user_id = "1"
turn = service.chat(user_id, new_thread_id(), "I am Evgeny, a software engineer on TaskManager.")
print("TURN 1  memory_updated:", turn.memory_updated)
turn = service.chat(user_id, new_thread_id(), "How can I set up security configurations?")
print("TURN 2  memory_updated:", turn.memory_updated)
print("\nprofile now:", repr(service.get_profile(user_id).text))

print("\nhistory (oldest first):")
for version in service.get_history(user_id):
    print(" ", repr(version.text))
service.close()

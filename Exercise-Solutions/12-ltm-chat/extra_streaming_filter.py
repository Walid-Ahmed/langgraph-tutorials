# extra_streaming_filter.py: Extra exercise (cut from the printed Chapter 12), what on_token receives with and without the `langgraph_node == CHAT_NODE` test.
# Turn 1 uses MemoryChatService.chat as it is; turn 2 runs the same stream loop (Listing 12.8) with the test removed.
# No API key: scripted models that stream word by word, everything in RAM. Run from the repo root:
#   python Exercise-Solutions/12-ltm-chat/extra_streaming_filter.py

from scripted import ScriptedModel  # first: puts 9-LTM_chat/ on the import path

from langchain_core.messages import AIMessageChunk, HumanMessage  # noqa: E402

from ltm_chat import MemoryChatService, load_settings, new_thread_id  # noqa: E402


def show(token: str) -> None:
    """The on_token callback: print each token as it arrives, like the chat bubble."""
    print(token, end="", flush=True)


def chat_without_filter(service, user_id, thread_id, text, on_token):
    """The loop from MemoryChatService.chat, minus the node test."""
    config = {"configurable": {"thread_id": thread_id, "user_id": user_id}}
    turn_input = {"messages": [HumanMessage(content=text)]}
    for mode, payload in service.graph.stream(
        turn_input, config, stream_mode=["messages", "values"]
    ):
        if mode == "messages":
            chunk, meta = payload
            if isinstance(chunk, AIMessageChunk) and chunk.content:   # node test removed
                on_token(chunk.content)


PROFILE_V1 = "- Name: Sam\n- Project: TaskManager"
PROFILE_V2 = "- Name: Sam\n- Project: TaskManager\n- Tools: Docker"

chat_model = ScriptedModel(replies=[
    "Hi Sam! Happy to help with TaskManager.",
    "Nice, Sam. Docker will make TaskManager easy to ship.",
])
memory_model = ScriptedModel(replies=[PROFILE_V1, PROFILE_V2])
service = MemoryChatService.from_settings(
    load_settings(), chat_model=chat_model, memory_model=memory_model
)
user_id = "sam"
thread_id = new_thread_id()

print("With the filter (MemoryChatService.chat):")
service.chat(user_id, thread_id, "I'm Sam, I build TaskManager.", on_token=show)

print("\n\nWithout the filter:")
chat_without_filter(service, user_id, thread_id, "I also use Docker.", on_token=show)
print()
service.close()

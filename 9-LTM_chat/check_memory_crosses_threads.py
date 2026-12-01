# check_memory_crosses_threads.py: proves long-term memory crosses conversations, with no API key (Chapter 12, Section 12.9; a self-check, not printed in the book).
# Two turns of the real graph with scripted fake models: turn 1 in one thread, turn 2 in a new thread, same user.
# Needs only this project's requirements.txt; LTM_BACKEND=memory keeps everything off the disk. Run from 9-LTM_chat/:
#   python check_memory_crosses_threads.py

import os

os.environ["LTM_BACKEND"] = "memory"     # set before ltm_chat reads its settings

from langchain_core.language_models import BaseChatModel  # noqa: E402
from langchain_core.messages import AIMessage  # noqa: E402
from langchain_core.outputs import ChatGeneration, ChatResult  # noqa: E402

from ltm_chat import MemoryChatService, load_settings, new_thread_id  # noqa: E402


class ScriptedModel(BaseChatModel):
    """Returns canned replies in order, and keeps every system prompt it saw."""

    replies: list[str]
    seen: list[str] = []

    # **kwargs collects any extra named arguments LangChain passes; we don't need them.
    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        self.seen.append(str(messages[0].content))
        reply = self.replies[min(len(self.seen) - 1, len(self.replies) - 1)]
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])

    @property                      # read as model._llm_type, without parentheses
    def _llm_type(self) -> str:
        return "scripted"


PROFILE = "- Name: Evgeny\n- Role: Software engineer\n- Project: TaskManager (Java Spring Boot)"

chat_model = ScriptedModel(seen=[], replies=[
    "Hi Evgeny! Happy to help with TaskManager.",
    "Sure, Evgeny! Since TaskManager is a Spring Boot app, add spring-boot-starter-security.",
])
# Turn 1 learns three facts; turn 2 states nothing new, so the model says NO_UPDATE.
memory_model = ScriptedModel(replies=[PROFILE, "NO_UPDATE"], seen=[])

service = MemoryChatService.from_settings(
    load_settings(), chat_model=chat_model, memory_model=memory_model
)

user_id = "1"
thread_one, thread_two = new_thread_id(), new_thread_id()

turn = service.chat(user_id, thread_one, "I am Evgeny, a software engineer on TaskManager.")
print("TURN 1  thread", thread_one)
print("  messages in this thread :", len(service.get_messages(thread_one)))
print("  memory_updated          :", turn.memory_updated)
print("  profile after           :", repr(turn.memory_after))

turn = service.chat(user_id, thread_two, "How can I set up security configurations?")
print("\nTURN 2  thread", thread_two, "(new conversation, same user)")
print("  messages in this thread :", len(service.get_messages(thread_two)))
print("  memory_updated          :", turn.memory_updated)
print("  reply                   :", turn.reply)

# The chat node's system prompt for turn 2 is the second one that fake saw,
# and it is the one that proves the point.
print("\n  turn 2's system prompt contains the profile:", PROFILE in chat_model.seen[1])
print("  profile is unchanged                       :", service.get_profile(user_id).text == PROFILE)
service.close()

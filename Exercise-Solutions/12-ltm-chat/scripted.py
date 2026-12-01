# scripted.py: shared setup for the Chapter 12 exercise solutions. It is imported, not run.
# Puts 9-LTM_chat/ on the import path so `import ltm_chat` works from anywhere, keeps
# both memories in RAM (LTM_BACKEND=memory), and defines ScriptedModel: the fake model
# of 9-LTM_chat/check_memory_crosses_threads.py, extended so it can also stream its reply word by word.

import os
import re
import sys
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import Field

# Exercise-Solutions/12-ltm-chat/ -> Exercise-Solutions/ -> repo root
CHAPTER_DIR = Path(__file__).resolve().parents[2] / "9-LTM_chat"
sys.path.insert(0, str(CHAPTER_DIR))

# Set before ltm_chat reads its settings; a .env never overrides it.
os.environ["LTM_BACKEND"] = "memory"


class ScriptedModel(BaseChatModel):
    """Returns canned replies in order, and keeps every system prompt it saw."""

    replies: list[str]
    seen: list[str] = Field(default_factory=list)

    def _next_reply(self, messages) -> str:
        self.seen.append(str(messages[0].content))
        return self.replies[min(len(self.seen) - 1, len(self.replies) - 1)]

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        reply = self._next_reply(messages)
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        # LangGraph's "messages" stream mode asks for tokens, the way a real
        # chat API sends them. One word (with its trailing space) per chunk.
        reply = self._next_reply(messages)
        for word in re.findall(r"\S+\s*", reply):
            chunk = ChatGenerationChunk(message=AIMessageChunk(content=word))
            if run_manager:
                run_manager.on_llm_new_token(word, chunk=chunk)
            yield chunk

    @property
    def _llm_type(self) -> str:
        return "scripted"

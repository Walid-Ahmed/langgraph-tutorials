"""Reading LangChain messages.

Both the API and the CLI need the text of a reply and the tools that ran,
so the awkward bits live here once instead of in each caller.
"""

from typing import Any


def message_text(message: Any) -> str:
    """Text of a LangChain message.

    `isinstance` is checked before `callable` on purpose: in langchain 1.x
    `.text` is a property returning a callable str subclass, and calling it
    emits a deprecation warning.
    """
    text = getattr(message, "text", None)
    if isinstance(text, str):
        if text.strip():
            return text
    elif callable(text):  # older versions exposed .text() as a method
        try:
            value = text()
        except TypeError:
            value = None
        if isinstance(value, str) and value.strip():
            return value

    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") in (None, "text")
        )
    return ""


def tools_used(messages: list[Any]) -> list[str]:
    """Names of the tools called across these messages, in order, deduplicated.

    Note this reflects everything in the list it is given. For a checkpointed
    thread that is the whole conversation, not just the latest turn.
    """
    names: list[str] = []
    for message in messages:
        for call in getattr(message, "tool_calls", None) or []:
            name = call.get("name") if isinstance(call, dict) else getattr(call, "name", None)
            if name and name not in names:
                names.append(name)
    return names

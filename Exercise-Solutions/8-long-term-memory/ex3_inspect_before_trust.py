# Run from the repository root:
#   python "Exercise-Solutions/8-long-term-memory/ex3_inspect_before_trust.py"
#
# Exercise 11.1 — Inspect before you trust (Appendix B, Listing B.28)
#
# What it does:
#   04_semantic_memory_tools.py's study assistant, with a third run in which
#   Maya says "My interviews are in March." It prints what a search for
#   "deadline" finds (with scores), then asks "How long do I have to prepare?"
#
# What it demonstrates (Chapter 11 — semantic memory):
#   - search ranks memories by similarity to the query, not by age or truth
#   - two changes that let the agent UPDATE a fact instead of piling up a new one:
#       1. the recalled facts show each memory's id, so the model has an id to
#          pass to manage_memory(action="update", id=...)
#       2. a wrap_tool_call middleware turns a tool error (LangMem raises
#          ValueError for an update with no id) into a ToolMessage, so the model
#          sees the mistake and can try again instead of the whole run crashing
#
# Prerequisites: OPENAI_API_KEY in the repo-root .env (chat model + embeddings); langmem.
#
# Expected output (wording and scores vary; the structure should not):
#   three runs, each with "[memory] recalled N fact(s)"; run 2 shows a
#   manage_memory call (create, or update with an id); then the "deadline"
#   search with one score per saved fact; then an answer that uses March.

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt, wrap_tool_call
from langchain_core.messages import ToolMessage
from langgraph.config import get_config
from langgraph.store.memory import InMemoryStore
from langmem import create_manage_memory_tool

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")

store = InMemoryStore(index={"embed": "openai:text-embedding-3-small", "dims": 1536})
FACTS_NAMESPACE = ("assistant", "{langgraph_user_id}", "facts")

SYSTEM_PROMPT = (
    "You are a helpful study assistant. "
    "When the user states a stable fact about themselves (goals, background, "
    "preferences), save it with manage_memory. "
    # New: how to change a fact instead of adding a second, conflicting one.
    "If it changes or adds detail to a fact listed below, update that fact instead: "
    "call manage_memory with action='update', the fact's id, and the full new content. "
    "Use the facts under 'What you know about this user' to personalize every answer, "
    "and never claim to remember anything that is not listed there."
)


def facts_namespace(user_id: str) -> tuple[str, str, str]:
    return ("assistant", user_id, "facts")


@dynamic_prompt
def recall_facts(request: ModelRequest) -> str:
    """Runs before every model call: read memory in code, so it is never skipped."""
    user_id = get_config()["configurable"]["langgraph_user_id"]
    question = next((m.content for m in reversed(request.messages) if m.type == "human"), "")
    found = store.search(facts_namespace(user_id), query=question, limit=5)
    print(f"  [memory] recalled {len(found)} fact(s) for {user_id}")
    # New: each line carries the memory's id (its Store key), the handle an update needs.
    facts = "\n".join(f"- [id {item.key}] {item.value['content']}" for item in found)
    return f"{SYSTEM_PROMPT}\n\nWhat you know about this user:\n{facts or '- (nothing saved yet)'}"


@wrap_tool_call
def report_tool_errors(request, handler):
    """Hand a failing tool call back to the model as an error message, not a crash."""
    try:
        return handler(request)
    except ValueError as error:    # e.g. LangMem: action="update" with no id
        print(f"  [tool error] {error}")
        return ToolMessage(content=f"Error: {error}. Fix the arguments and call the tool again.",
                           tool_call_id=request.tool_call["id"], status="error")


agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=[create_manage_memory_tool(namespace=FACTS_NAMESPACE)],
    middleware=[recall_facts, report_tool_errors],
    store=store,
)


def run(title: str, text: str, config: dict) -> None:
    print(f"\n=== {title}: {text}")
    initial_state = {"messages": [{"role": "user", "content": text}]}
    result = agent.invoke(initial_state, config=config)
    for message in result["messages"]:
        for call in getattr(message, "tool_calls", []):
            print(f"  tool call: {call['name']}({call['args']})")
    print(f"  reply: {result['messages'][-1].content}")


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Missing OPENAI_API_KEY. Add it to the repository-root .env file.")
    config = {"configurable": {"langgraph_user_id": "maya"}}

    run("RUN 1", "I'm preparing for data-engineering interviews, and I prefer examples in Python.", config)
    run("RUN 2", "Give me one practice question.", config)
    run("RUN 3", "My interviews are in March.", config)

    print("\n=== What a search for 'deadline' finds (score, then the saved fact)")
    for item in store.search(facts_namespace("maya"), query="deadline"):
        print(f"  {item.score:.2f}  {item.value['content']}")

    run("RUN 4", "How long do I have to prepare?", config)


if __name__ == "__main__":
    main()

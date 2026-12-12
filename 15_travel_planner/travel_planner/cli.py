"""Interactive terminal client."""

import sys
import uuid

from travel_planner.agents.supervisor import create_supervisor_agent
from travel_planner.config import settings
from travel_planner.messages import message_text


def _use_utf8() -> None:
    """Keep the emoji from crashing a redirected or cp1252 console."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def stream_response(agent, query: str, config: dict) -> None:
    """Stream the agent's response and print messages"""
    print(f"\U0001f4dd User: {query}\n")
    print("-" * 50)

    for step in agent.stream(
        {"messages": [{"role": "user", "content": query}]},
        config=config,
    ):
        for update in step.values():
            if not isinstance(update, dict):
                continue
            for message in update.get("messages", []):
                if getattr(message, "tool_calls", None):
                    for tool_call in message.tool_calls:
                        print(f"\n\U0001f527 Calling: {tool_call['name']}")
                elif message.__class__.__name__ == "AIMessage":
                    text = message_text(message)
                    if text:
                        print(f"\n\U0001f916 Assistant:\n{text}")


def main() -> None:
    """Run an interactive mode for queries"""
    _use_utf8()

    print("\n" + "=" * 70)
    print("SMART TRAVEL PLANNER - Interactive Mode")
    print("=" * 70 + "\n")
    print(f"Initializing agents on {settings.model_name} ....")

    missing = settings.missing_key()
    if missing:
        print(f"\u274c {missing} is not set. Put it in .env or export it, then retry.")
        return

    try:
        supervisor = create_supervisor_agent()
    except Exception as exc:  # noqa: BLE001 - shown to the user, not raised
        print(f"\u274c Error: {exc}")
        return

    print("\u2705 Ready! Type your planning questions.\n")
    print("Commands: 'quit' to exit, 'new' for new conversation\n")

    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    while True:
        try:
            query = input("\n\U0001f464 You: ").strip()

            if query.lower() == "quit":
                print("\n\U0001f44b Goodbye! Happy Travels!")
                break
            if query.lower() == "new":
                thread_id = str(uuid.uuid4())
                config = {"configurable": {"thread_id": thread_id}}
                print("\U0001f195 Started new conversation!")
                continue
            if not query:
                continue

            stream_response(supervisor, query, config)

        except KeyboardInterrupt:
            print("\n\n\U0001f44b Goodbye!")
            break
        except EOFError:
            break

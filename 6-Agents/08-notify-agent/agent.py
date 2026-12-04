# agent.py: a notify agent whose tools act in the world, guarded in code (Chapter 8, Listing 8.3).
# Three requests: a Telegram reminder, an email to yourself, a Discord update. NOTIFY_DRY_RUN=1 sends nothing.
# Needs OPENAI_API_KEY in .env, plus the account settings in .env.example. Dry run from the repository root
# (GMAIL_ADDRESS stands in for your own address, so the allow-list accepts it):
#   NOTIFY_DRY_RUN=1 GMAIL_ADDRESS=me@example.com python "6-Agents/08-notify-agent/agent.py"

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ToolCallLimitMiddleware
from langchain_core.messages import HumanMessage, ToolMessage

load_dotenv()
sys.path.append(str(Path(__file__).resolve().parent))      # so `import tools` finds ./tools
from tools import NOTIFY_TOOLS  # noqa: E402

MY_EMAIL = os.getenv("GMAIL_ADDRESS", "me@example.com")   # your own address, from .env

SYSTEM_PROMPT = (
    "You are a personal assistant that can notify the user. "
    "Use send_telegram_message for short reminders. "
    f"Use send_email for longer content; the user's own address is {MY_EMAIL}. "
    "Use send_discord_message for updates meant for the team channel. "
    "Send each message once, then confirm in one sentence what you sent."
)

agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=NOTIFY_TOOLS,
    system_prompt=SYSTEM_PROMPT,
    # No tool_name: at most one send of any kind per run, whatever the model decides.
    middleware=[ToolCallLimitMiddleware(run_limit=1)],
)

requests = ["Send me a Telegram reminder to review Chapter 8 tonight at 9.",
            "Email me a three-line summary of what an AI agent is, subject 'Agent notes'.",
            "Tell the team on Discord that the Chapter 8 draft is ready for review."]
for request in requests:
    initial_state = {"messages": [HumanMessage(request)]}
    result = agent.invoke(initial_state)
    print(f"\nRequest: {request}")
    for m in result["messages"]:
        if isinstance(m, ToolMessage):
            print(f"  tool: {m.name} -> {m.content}")
    print(f"  agent: {result['messages'][-1].content}")

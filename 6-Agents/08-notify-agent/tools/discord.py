# discord.py: the send_discord_message tool, to one configured channel (Chapter 8, Listing 8.2).
# Needs DISCORD_WEBHOOK_URL in .env; NOTIFY_DRY_RUN=1 prints instead of sending.
# Not run directly; agent.py imports it. Run the agent from the repository root:
#   python "6-Agents/08-notify-agent/agent.py"

import os

import requests
from langchain_core.tools import tool


@tool
def send_discord_message(text: str) -> str:
    """Post a message to the user's team Discord channel.

    Use this for updates meant for the team channel rather than the user alone.
    The channel is fixed by configuration; you cannot choose another one.
    """
    if os.getenv("NOTIFY_DRY_RUN") == "1":
        print(f"[DRY RUN] Discord -> {text!r}")
        return "Sent (dry run: printed above, not delivered)."
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        return "Discord is not configured (DISCORD_WEBHOOK_URL missing)."
    try:
        response = requests.post(webhook_url, json={"content": text[:2000]}, timeout=10)
    except requests.RequestException:
        # The error text holds the webhook URL, which is a secret: don't pass it on.
        return "Discord could not be reached (network error). Nothing was sent."
    return "Discord message posted." if response.ok else f"Discord error {response.status_code}"

# telegram.py: the send_telegram_message tool, always to the user's own chat (Chapter 8, Listing 8.2).
# Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env; NOTIFY_DRY_RUN=1 prints instead of sending.
# Not run directly; agent.py imports it. Run the agent from the repository root:
#   python "6-Agents/08-notify-agent/agent.py"

import os

import requests
from langchain_core.tools import tool


@tool
def send_telegram_message(text: str) -> str:
    """Send a short text message to the user's own Telegram chat.

    Use this for quick personal notifications and reminders. The message always
    goes to the user; you cannot choose another recipient.
    """
    if os.getenv("NOTIFY_DRY_RUN") == "1":
        print(f"[DRY RUN] Telegram -> {text!r}")
        return "Sent (dry run: printed above, not delivered)."
    token, chat_id = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return "Telegram is not configured (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing)."
    try:
        response = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                                 json={"chat_id": chat_id, "text": text}, timeout=10)
    except requests.RequestException:
        # The error text holds the URL, and the URL holds the bot token: don't pass it on.
        return "Telegram could not be reached (network error). Nothing was sent."
    return "Telegram message sent." if response.ok else f"Telegram error {response.status_code}"

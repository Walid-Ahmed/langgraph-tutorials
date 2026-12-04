# gmail.py: the send_email tool, which only emails approved addresses (Chapter 8, Listing 8.1).
# Needs GMAIL_ADDRESS and a Gmail App Password (GMAIL_APP_PASSWORD) in .env; ALLOWED_EMAIL_RECIPIENTS is optional.
# Not run directly; agent.py imports it. Run the agent from the repository root:
#   python "6-Agents/08-notify-agent/agent.py"

import os
import smtplib
from email.message import EmailMessage
from langchain_core.tools import tool


def _allowed_recipients() -> set[str]:     # the leading _ marks a helper, not a tool
    configured = os.getenv("ALLOWED_EMAIL_RECIPIENTS") or os.getenv("GMAIL_ADDRESS", "")
    # A set of cleaned-up addresses, one per comma-separated entry, skipping empty ones.
    return {address.strip().lower() for address in configured.split(",") if address.strip()}


@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email from the user's Gmail account.

    Use this when the user asks to email something. `to` must be one of the
    user's approved recipients; keep the subject short and the body plain text.
    """
    if to.strip().lower() not in _allowed_recipients():
        return f"Refused: {to} is not an approved recipient."    # the code decides

    if os.getenv("NOTIFY_DRY_RUN") == "1":
        print(f"[DRY RUN] Email -> to={to!r} subject={subject!r}\n{body}")
        return "Sent (dry run: printed above, not delivered)."

    sender, password = os.getenv("GMAIL_ADDRESS"), os.getenv("GMAIL_APP_PASSWORD")
    if not sender or not password:
        return "Gmail is not configured (GMAIL_ADDRESS / GMAIL_APP_PASSWORD missing)."

    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = sender, to, subject   # three assignments in one line
    message.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
            smtp.login(sender, password)
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError) as error:
        return f"Email failed: {error}"
    return f"Email sent to {to}."

# 07_friday_inbox.py: Chapter 1's Friday inbox, one email at a time (Chapter 4, Listing 4.4).
# A branch skips emails that need no reply; a loop sends weak drafts back to be rewritten.
# Code sorts and checks; a model writes and rewrites; three checks at most per email.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "4-Conditional Edges/07_friday_inbox.py"

from typing_extensions import TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

load_dotenv()                                       # reads OPENAI_API_KEY from .env
llm = ChatOpenAI(model="gpt-4o", temperature=0)     # built once, reused by every call

MAX_CHECKS = 3                                      # the counted exit
MAX_WORDS = 80                                      # a reply longer than this is too long
AWAY_NOTE = "I'm on vacation all next week"         # the fact a meeting reply must mention
MY_NAME = "Sam"                                     # you: the person the replies are from
# Words that claim something was already done; this script only writes replies.
CLAIMS = ["attached", "i have sent", "i have resent", "i've sent", "i've resent"]


class InboxState(TypedDict):
    sender: str         # who sent the email
    body: str           # the email's text
    kind: str           # written by classify_node: "newsletter", "notice", "meeting" or "other"
    draft: str          # the reply being written
    problem: str        # written by check_node: what's wrong with the draft ("" if nothing)
    checks: int         # how many checks so far
    result: str         # what happened to this email


def classify_node(state: InboxState) -> dict:
    # Plain keyword rules: cheap, and good enough to sort these emails.
    text = state["body"].lower()
    if "unsubscribe" in text:
        kind = "newsletter"
    elif "has shipped" in text or "tracking number" in text:
        kind = "notice"
    elif "meet" in text:
        kind = "meeting"
    else:
        kind = "other"
    return {"kind": kind}


def skip_node(state: InboxState) -> dict:
    return {"result": f"Skipped ({state['kind']})"}


def draft_node(state: InboxState) -> dict:
    # The first lap writes a reply; later laps rewrite it to fix the problem check_node found.
    if state["problem"]:
        prompt = (f"Rewrite this email reply to fix this problem: {state['problem']} "
                  f"Keep the rest as it is. Reply with the email text only.\n\n{state['draft']}")
    else:
        prompt = (f"You are {MY_NAME}. Write a short, polite reply to this email from "
                  f"{state['sender']}. Greet {state['sender']} by name and sign as {MY_NAME}. "
                  f"Reply with the email text only.\n\n{state['body']}")
    return {"draft": llm.invoke(prompt).content, "result": "Needs you"}


def check_node(state: InboxState) -> dict:
    # The check is plain code: it returns what's wrong, or "" when the draft is fine.
    draft = state["draft"]
    if len(draft.split()) > MAX_WORDS:
        problem = f"It is longer than {MAX_WORDS} words. Make it shorter."
    elif state["kind"] == "meeting" and "vacation" not in draft.lower():
        problem = f"Don't accept a time. Say '{AWAY_NOTE}' and offer the week after."
    elif any(claim in draft.lower() for claim in CLAIMS):
        problem = "Nothing has been sent or attached yet. Say you'll send it instead."
    else:
        problem = ""
    checks = state["checks"] + 1                    # count this check
    print(f"  check {checks}: {problem or 'OK'}")
    return {"problem": problem, "checks": checks}


def approve_node(state: InboxState) -> dict:
    return {"result": "Ready to send"}


def route_by_kind(state: InboxState) -> str:
    if state["kind"] in ("newsletter", "notice"):
        return "skip"               # nothing to answer
    return "reply"


def route_after_check(state: InboxState) -> str:
    if state["problem"] == "":
        return "approve"            # the draft passed every rule
    if state["checks"] >= MAX_CHECKS:
        return "give_up"            # checks used up: leave it for a person
    return "rewrite"                # otherwise send it back with the problem


graph = StateGraph(InboxState)
graph.add_node("classify_node", classify_node)
graph.add_node("skip_node", skip_node)
graph.add_node("draft_node", draft_node)
graph.add_node("check_node", check_node)
graph.add_node("approve_node", approve_node)

graph.add_edge(START, "classify_node")
kind_mapping = {"skip": "skip_node", "reply": "draft_node"}
graph.add_conditional_edges("classify_node", route_by_kind, kind_mapping)
graph.add_edge("draft_node", "check_node")
check_mapping = {"approve": "approve_node", "rewrite": "draft_node", "give_up": END}
graph.add_conditional_edges("check_node", route_after_check, check_mapping)
graph.add_edge("skip_node", END)
graph.add_edge("approve_node", END)
app = graph.compile()

config = {"recursion_limit": 25}                    # the backstop, set on every run

inbox = [
    {"sender": "Tech Weekly", "body": "This week's top 10 AI stories. Click here to unsubscribe."},
    {"sender": "ShopFast", "body": "Your order has shipped. Your tracking number is 1Z999."},
    {"sender": "Maya", "body": "Can we meet next Tuesday at 10 to plan the Q1 launch?"},
    {"sender": "Omar", "body": "Thanks for the report. Could you resend the slides as a PDF?"},
]
for email in inbox:
    initial_state = {"sender": email["sender"], "body": email["body"], "kind": "",
                     "draft": "", "problem": "", "checks": 0, "result": ""}
    print(f"From {email['sender']}: {email['body']!r}")   # !r prints the text with its quotes
    final_state = app.invoke(initial_state, config=config)
    print(f"  {final_state['kind']} -> {final_state['result']}")
    if final_state["draft"]:
        print(f"  Reply: {final_state['draft']}")
    print()

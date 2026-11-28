# 02_review_with_skill.py: the review method in a file (Chapter 11, Listing 11.9).
# load_skill reads skills/paper_review/SKILL.md into the state; review_paper adds it to the model's messages.
# Needs OPENAI_API_KEY in the repo-root .env. Run from the repository root:
#   python "8-Long-Term-Memory/07-skills/02_review_with_skill.py"

import os
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

HERE = Path(__file__).resolve().parent             # the folder this script lives in
load_dotenv(HERE.parents[1] / ".env")               # two folders up: the repository root

model = init_chat_model("openai:gpt-4o-mini", temperature=0)

PAPER = """
We propose AQR, a retrieval-augmented generation method that rewrites each user
query before retrieval. A small model generates three rewrites and the union of
their results is passed to the generator. On two open-domain QA benchmarks, AQR
improves top-5 retrieval accuracy over BM25 and a dense retriever.
"""


class ReviewState(TypedDict):
    paper: str
    skill_instructions: str
    review: str


# Short and general: the method is no longer part of the agent's own prompt.
SYSTEM_PROMPT = (
    "You are a professional research assistant. "
    "Follow the specialized instructions below when performing the task."
)


def load_skill(state: ReviewState) -> dict:
    """Read the skill file and return it as a partial state update."""
    skill_path = HERE / "skills" / "paper_review" / "SKILL.md"
    text = skill_path.read_text(encoding="utf-8")
    print(f"[skill] loaded {skill_path.relative_to(HERE)} ({len(text.split())} words)\n")
    return {"skill_instructions": text}


def review_paper(state: ReviewState) -> dict:
    """Build the model's context from the general prompt plus the loaded skill."""
    # The skill reaches the model only because this line adds it to the messages.
    system = SYSTEM_PROMPT + "\n\nSpecialized instructions:\n" + state["skill_instructions"]
    reply = model.invoke([SystemMessage(system), HumanMessage(state["paper"])])
    return {"review": reply.content}


builder = StateGraph(ReviewState)
builder.add_node("load_skill", load_skill)
builder.add_node("review_paper", review_paper)
builder.add_edge(START, "load_skill")
builder.add_edge("load_skill", "review_paper")
builder.add_edge("review_paper", END)
graph = builder.compile()


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Missing OPENAI_API_KEY. Add it to the repository-root .env file.")

    initial_state = {"paper": PAPER, "skill_instructions": "", "review": ""}
    result = graph.invoke(initial_state)
    print(result["review"])


if __name__ == "__main__":
    main()

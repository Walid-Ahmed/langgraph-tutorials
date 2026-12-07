# ex2_approve_procedural.py: a human gate on procedural memory (Chapter 11, Exercise 11.4; Appendix B, Listing B.29).
# 8-Long-Term-Memory/06_procedural_memory.py, except that every section the optimizer
# wants to change is shown OLD vs NEW and saved only if you type y.
# Needs OPENAI_API_KEY in the repo-root .env; langmem. Interactive. Run from the repository root:
#   python "Exercise-Solutions/8-long-term-memory/ex2_approve_procedural.py"

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.store.memory import InMemoryStore
from langmem import create_multi_prompt_optimizer

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")

store = InMemoryStore()  # no index: sections are read by exact key
model = init_chat_model("openai:gpt-4o-mini", temperature=0)
# The optimizer rewrites instructions, so it gets the stronger model and temperature 0.
optimizer = create_multi_prompt_optimizer(init_chat_model("openai:gpt-4o", temperature=0),
                                         kind="prompt_memory")

DEFAULT_SECTIONS = {
    "tone": "Be friendly and encouraging.",
    "answer_format": "Explain the concept thoroughly with background and examples.",
}

# when_to_update tells the optimizer which feedback each section is responsible for.
SECTION_SPECS = {
    "tone": {"key": "tone",
             "when_to_update": "Update when feedback is about tone or attitude."},
    "answer-format": {"key": "answer_format",
                      "when_to_update": "Update when feedback is about length, structure or what an answer must include."},
}


def instructions_namespace(user_id: str) -> tuple[str, str, str]:
    return ("assistant", user_id, "instructions")


def seed_defaults(user_id: str) -> None:
    """Write defaults only if missing: never overwrite learned instructions."""
    for key, text in DEFAULT_SECTIONS.items():
        if store.get(instructions_namespace(user_id), key) is None:
            store.put(instructions_namespace(user_id), key, {"prompt": text, "source": "default"})


def read_section(user_id: str, key: str) -> str:
    return store.get(instructions_namespace(user_id), key).value["prompt"]


def write_section(user_id: str, key: str, text: str) -> None:
    store.put(instructions_namespace(user_id), key, {"prompt": text, "source": "approved_feedback"})


def build_system_prompt(user_id: str) -> str:
    seed_defaults(user_id)
    return (
        "You are a study assistant.\n"
        f"Tone: {read_section(user_id, 'tone')}\n"
        f"Answer format: {read_section(user_id, 'answer_format')}"
    )


def ask(user_id: str, question: str) -> str:
    reply = model.invoke([{"role": "system", "content": build_system_prompt(user_id)},
                          {"role": "user", "content": question}])
    return reply.content


def learn_from_feedback(user_id, question, answer, feedback) -> list[str]:
    prompts = [{"name": name,                            # build prompts, call optimizer
                "prompt": read_section(user_id, spec["key"]),
                "update_instructions": ("Rewrite the whole section as one rule that includes everything "
                                        "the feedback asks for. Delete any part of the old section that "
                                        "the feedback contradicts. Write only the rule's text, with no "
                                        "tags, labels or placeholders."),
                "when_to_update": spec["when_to_update"]}
               for name, spec in SECTION_SPECS.items()]
    trajectory = [HumanMessage(question), AIMessage(answer)]
    optimizer_input = {"trajectories": [(trajectory, feedback)], "prompts": prompts}
    proposed = optimizer.invoke(optimizer_input)
    updated = []
    for p in proposed:
        spec = SECTION_SPECS[p["name"]]
        old = read_section(user_id, spec["key"])
        if p["prompt"] == old:
            continue
        print(f"\n--- {p['name']} ---\nOLD: {old}\nNEW: {p['prompt']}")
        if input("Save this change? (y/n) ").strip().lower() == "y":
            write_section(user_id, spec["key"], p["prompt"])
            updated.append(p["name"])
    return updated


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("Missing OPENAI_API_KEY. Add it to the repository-root .env file.")

    user = "maya"
    question = "What is a Python generator?"
    before = ask(user, question)
    print(f"{before}\n({len(before.split())} words)")

    feedback = "Too long. Keep answers under 100 words and end with one practice question."
    print(f"\nFEEDBACK: {feedback}")
    updated = learn_from_feedback(user, question, before, feedback)
    print("\nSaved sections:", updated or ["none"])
    print(build_system_prompt(user))


if __name__ == "__main__":
    main()

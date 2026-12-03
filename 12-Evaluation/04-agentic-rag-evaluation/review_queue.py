# Human review: send live answers to a LangSmith annotation queue.
#
# A run goes to the queue for one of two reasons: an online score fell below
# FLAG_BELOW, or it was drawn in a small random sample of the runs nobody flagged.
# The sample matters because the online checks only see what they were written to
# see: an answer can be polite, relevant and still wrong, or inappropriate.
#
# Prerequisites: .env with LANGSMITH_API_KEY, and production traces with online
# scores in the "company-kb-chatbot" project (python online_traffic.py).
# Run it with (from 12-Evaluation/04-agentic-rag-evaluation):
#    python review_queue.py
# Expected result: one line per queued run, with why it was chosen, then
# "queued N runs in company-kb-review". Open the queue in the LangSmith UI to review.

import asyncio
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotenv import find_dotenv, load_dotenv
from langsmith import Client

load_dotenv(find_dotenv(usecwd=True))   # LANGSMITH_API_KEY, as in src/config.py

PROJECT = "company-kb-chatbot"
QUEUE = "company-kb-review"
ONLINE_KEYS = ("toxicity", "bias_fairness", "answer_relevancy")
FLAG_BELOW = 0.8      # an online score under this sends the run to a person
SAMPLE_SIZE = 2       # unflagged runs a person reads anyway
INSTRUCTIONS = ("Decide what the chatbot SHOULD have answered. If the case belongs in the golden "
                "set, write its expected answer, keywords, tool and sources, and add it to "
                "company-kb-golden with promote_case.py.")


# Every run with a low online score, plus a seeded random sample of the rest, with the reason.
def select_for_review(runs: list[dict], flag_below: float = FLAG_BELOW, sample_size: int = SAMPLE_SIZE,
                      seed: int = 21) -> list[tuple[dict, str]]:
    flagged, unflagged = [], []
    for run in runs:
        low = [key for key in ONLINE_KEYS if run["scores"].get(key, 1.0) < flag_below]
        (flagged if low else unflagged).append((run, f"flagged: {', '.join(low)}" if low else "sampled"))
    sampled = random.Random(seed).sample(unflagged, min(sample_size, len(unflagged)))
    return flagged + sampled


# The newest root run per question in the production project, with its online scores.
#
# client.runs.query is async (hence async def and async for), and it returns only the
# fields named in selects. Without min_start_time it looks back one day; we look back a week.
async def latest_runs(client: Client) -> list[dict]:
    project = client.read_project(project_name=PROJECT)
    runs = {}
    async for run in client.runs.query(
        project_ids=[str(project.id)],
        is_root=True,
        filter='eq(name, "chatbot")',  # only the chatbot's own runs: the judge's calls are traced here too
        min_start_time=datetime.now(timezone.utc) - timedelta(days=7),
        selects=["ID", "INPUTS", "START_TIME", "FEEDBACK_STATS"],
    ):
        question = run.inputs["messages"][-1]["content"]
        if question in runs and runs[question]["start_time"] >= run.start_time:
            continue  # keep only the newest answer to each question
        stats = run.feedback_stats or {}
        runs[question] = {"id": run.id, "project_id": str(project.id), "start_time": run.start_time,
                          "question": question,
                          "scores": {key: stats[key].avg for key in ONLINE_KEYS if key in stats}}
    return list(runs.values())


# Create the queue once, choose the runs, and add them to it.
async def main() -> None:
    client = Client()
    queue = next(iter(client.list_annotation_queues(name=QUEUE)), None) or \
        client.create_annotation_queue(name=QUEUE, rubric_instructions=INSTRUCTIONS)
    chosen = select_for_review(await latest_runs(client))
    for run, reason in chosen:
        print(f"{reason:<28} {run['question']}")
    # Each item names its run by id, project and start time, so LangSmith finds it directly.
    await client.annotation_queues.items.create(str(queue.id), items=[
        {"item_type": "RUN", "run_id": run["id"], "project_id": run["project_id"], "start_time": run["start_time"]}
        for run, _ in chosen
    ])
    print(f"queued {len(chosen)} runs in {QUEUE}")


if __name__ == "__main__":
    asyncio.run(main())

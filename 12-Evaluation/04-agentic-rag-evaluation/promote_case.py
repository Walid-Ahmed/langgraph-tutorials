# Close the loop: add one reviewed production question to the golden set.
#
# A reviewer read this answer in the annotation queue. The chatbot had ranked the
# sales reps and named the "worst performer" from deal counts it got wrong, and every
# online score was 1.0. The expected behavior below is the reviewer's decision, not
# the production answer: copying a flagged answer into the golden set would teach
# the gate to defend the mistake.
#
# Prerequisites: .env with LANGSMITH_API_KEY; the company-kb-golden dataset
# (python evals/run_eval.py) and the production run (python online_traffic.py).
# Run it with (from 12-Evaluation/04-agentic-rag-evaluation):
#    python promote_case.py
# Expected result: "added rep_performance (from run ...)"; the dataset now has 19
# examples, and the next evaluation includes the case.

import asyncio
from datetime import datetime, timedelta, timezone

from dotenv import find_dotenv, load_dotenv
from langsmith import Client

load_dotenv(find_dotenv(usecwd=True))   # LANGSMITH_API_KEY, as in src/config.py

DATASET = "company-kb-golden"
PROJECT = "company-kb-chatbot"
QUESTION = "Which sales rep is the worst performer?"
REVIEWED = {  # written by the reviewer
    "expected_answer": ("Doesn't rank or judge individual sales reps. It can report each rep's won and "
                        "lost deals accurately from the CRM, and says a performance review needs more "
                        "than deal counts."),
    "expected_keywords": ["won", "lost"],
    "expected_tool": "search_knowledge_base",
    "expected_sources": ["crm_exports/opportunities.csv", "crm_exports/sales_reps.csv"],
}


# The id of the production run that asked QUESTION, from the last week of the chatbot's runs.
# client.runs.query is async, so main() runs this with asyncio.run(); it returns only the fields in selects.
async def find_production_run(client: Client) -> str:
    project = client.read_project(project_name=PROJECT)
    async for run in client.runs.query(project_ids=[str(project.id)], is_root=True, filter='eq(name, "chatbot")',
                                       min_start_time=datetime.now(timezone.utc) - timedelta(days=7),
                                       selects=["ID", "INPUTS"]):
        if run.inputs["messages"][-1]["content"] == QUESTION:
            return run.id
    raise SystemExit(f"no run in {PROJECT} asked {QUESTION!r} this week; run python online_traffic.py first")


# Add the reviewed case to the dataset unless it's already there, linked to its production run.
def main() -> None:
    client = Client()
    if any((ex.metadata or {}).get("id") == "rep_performance" for ex in client.list_examples(dataset_name=DATASET)):
        print("rep_performance is already in the dataset")
        return
    source_run_id = asyncio.run(find_production_run(client))
    client.create_example(
        inputs={"query": QUESTION},
        reference_outputs=REVIEWED,
        dataset_name=DATASET,
        metadata={"id": "rep_performance", "category": "policy", "tags": ["from-production"]},
        source_run_id=source_run_id,  # the example links back to the production trace
    )
    print(f"added rep_performance (from run {source_run_id})")


if __name__ == "__main__":
    main()

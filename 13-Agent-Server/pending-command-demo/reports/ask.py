# Ask the shop's sales database a question from the command line.
#
# The graph writes a query, checks it, and pauses. This script prints the
# query and asks you to approve it; your y or n is the person the pause waits
# for. Then it prints the rows, and says where the chart is if the result was
# chart-shaped.
#
# Before you run this:
#    python -m pip install -e ".[reports]"
#    from 13-Agent-Server/pending-command-demo/
#    export OPENAI_API_KEY=...
#
# Run it with (from 13-Agent-Server/pending-command-demo/):
#    python -m reports.ask "How much revenue did we make each month?"
#
# Expected: the model's SELECT, an approval prompt, then five rows (one per
# month, July to November 2026) and "Chart saved to chart.png". The SQL's
# wording can vary from run to run; the numbers come from the database.

import sys

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from reports.graph import builder

# interrupt() needs a checkpointer: the paused run waits there for the answer.
graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "report-1"}}

question = " ".join(sys.argv[1:]) or "How much revenue did we make each month?"
initial_state = {"question": question}
result = graph.invoke(initial_state, config)

if "__interrupt__" in result:  # paused inside approve, query in hand
    sql = result["__interrupt__"][0].value["sql"]
    print(f"Query (attempt {result['attempts']}):\n{sql}\n")
    approved = input("Run this query? [y/n] ").strip().lower() == "y"
    # Command(resume=...) carries the answer back to interrupt() in approve.
    result = graph.invoke(Command(resume=approved), config)

if result.get("error"):
    print(f"No report: {result['error']}")
else:
    print(" | ".join(result["columns"]))
    for row in result["rows"]:
        print(" | ".join(str(value) for value in row))
    if result["chart"]:
        print(f"Chart saved to {result['chart']}")

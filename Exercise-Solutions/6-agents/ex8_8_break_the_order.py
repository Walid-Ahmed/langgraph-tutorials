# ex8_8_break_the_order.py: the wedding supervisor from ex8_8_wedding_planner.py with a scripted supervisor
# that asks for the budget first (Chapter 8, Exercise 8.8, the "break it on purpose" part).
# Runs the graph twice: with the NEEDS_FIRST check, code reroutes the first hop to guest_list;
# without it, the budget node runs before any report exists and the run stops with a KeyError.
# No API key needed: the supervisor, the specialists and the writer are stand-ins that return fixed text.
# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex8_8_break_the_order.py"

import os
from pathlib import Path

from langchain_core.messages import AIMessage

# The real file builds its models when it loads; a placeholder key lets that happen.
# Nothing here calls OpenAI: every model is replaced below before the graph runs.
os.environ.setdefault("OPENAI_API_KEY", "not-used-by-this-script")

# Load the planner's definitions without running its real request at the bottom.
SOURCE = Path(__file__).resolve().parent / "ex8_8_wedding_planner.py"
code = SOURCE.read_text(encoding="utf-8")
code = code[:code.index('if __name__ == "__main__":')]
planner = {"__name__": "planner_module", "__file__": str(SOURCE)}
exec(compile(code, str(SOURCE), "exec"), planner)
Decision = planner["Decision"]


class ScriptedModel:
    """Stands in for a model: each invoke() returns the next answer from a list."""
    def __init__(self, answers):
        self.answers = list(answers)

    def invoke(self, _prompt):
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


class ScriptedAgent:
    """Stands in for a create_agent graph: returns a fixed report as the last message."""
    def __init__(self, report):
        self.report = report

    def invoke(self, _agent_input):
        return {"messages": [AIMessage(self.report)]}


def run(title, enforce_order):
    # The node functions look these names up when they run, so swapping them here is enough.
    planner["ENFORCE_ORDER"] = enforce_order
    planner["supervisor_llm"] = ScriptedModel([
        Decision(next="budget"),     # a supervisor that wants the budget first
        Decision(next="venue"),
        Decision(next="budget"),
        Decision(next="finish"),
    ])
    planner["guest_list_agent"] = ScriptedAgent("Plan for 112 guests.")
    planner["venue_agent"] = ScriptedAgent("Riverside Hall, Old Mill Loft and Harbour Ballroom fit.")
    planner["budget_agent"] = ScriptedAgent("Riverside Hall and Old Mill Loft stay under 18,000 CAD.")
    planner["writer_llm"] = ScriptedModel([AIMessage("Book Riverside Hall or Old Mill Loft.")])

    print(f"\n=== {title} ===")
    route = ["supervisor"]
    try:
        for update in planner["graph"].stream({"request": planner["REQUEST"]}, stream_mode="updates"):
            for node_name, written in update.items():
                if node_name == "supervisor":
                    route.append(written["path"][-1])
        print("Route:", " -> ".join(route))
    except KeyError as error:
        print("Route so far:", " -> ".join(route))
        print(f"The run stopped with KeyError: {error}")


run("With the NEEDS_FIRST check", enforce_order=True)
run("Without the NEEDS_FIRST check", enforce_order=False)

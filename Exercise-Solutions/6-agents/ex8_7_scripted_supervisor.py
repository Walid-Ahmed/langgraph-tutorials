# ex8_7_scripted_supervisor.py: the supervisor graph from 13_supervisor.py with every model scripted (Chapter 8, Exercise 8.7).
# Shows the two paths a real model rarely takes on a small question: a report sent back with
# feedback, and a supervisor that's never satisfied running into MAX_WORKER_RUNS.
# No API key needed: the supervisor, the specialists and the writer are stand-ins that return fixed text.
# Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex8_7_scripted_supervisor.py"

import os
import tempfile
from pathlib import Path

from langchain_core.messages import AIMessage

# The real file builds its models when it loads; a placeholder key lets that happen.
# Nothing here calls OpenAI: every model is replaced below before the graph runs.
os.environ.setdefault("OPENAI_API_KEY", "not-used-by-this-script")

# Load 13_supervisor.py's definitions without running its two real requests at the bottom.
SOURCE = Path(__file__).resolve().parents[2] / "6-Agents" / "13_supervisor.py"
code = SOURCE.read_text(encoding="utf-8")
code = code[:code.index("for request in REQUESTS:")]
sup = {"__name__": "supervisor_module", "__file__": str(SOURCE)}
exec(compile(code, str(SOURCE), "exec"), sup)
Decision = sup["Decision"]
# The writer saves a card; point it at a temporary folder so the real one isn't touched.
sup["RECIPE_CARD_FILE"] = Path(tempfile.gettempdir()) / "scripted_recipe_card.txt"


class ScriptedModel:
    """Stands in for a model: each invoke() returns the next answer from a list."""
    def __init__(self, answers):
        self.answers = list(answers)

    def invoke(self, _prompt):
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


class ScriptedAgent:
    """Stands in for a create_agent graph: returns its next report as the last message."""
    def __init__(self, reports):
        self.model = ScriptedModel(reports)

    def invoke(self, _agent_input):
        return {"messages": [AIMessage(self.model.invoke(None))]}


def run(title, supervisor_answers, nutrition_reports):
    # The node functions look these names up when they run, so swapping them here is enough.
    sup["supervisor_llm"] = ScriptedModel(supervisor_answers)
    sup["nutrition_agent"] = ScriptedAgent(nutrition_reports)
    sup["cost_agent"] = ScriptedAgent(["The soup costs 2.51 CAD in total, or 0.63 CAD per serving."])
    sup["writer_llm"] = ScriptedModel([AIMessage("Lentil soup for 4: 370 kcal and 0.63 CAD per serving.")])

    print(f"\n=== {title} ===")
    initial_state = {"request": sup["REQUESTS"][0]}
    route = ["supervisor"]
    for update in sup["graph"].stream(initial_state, stream_mode="updates"):
        for node_name, written in update.items():
            if node_name == "supervisor":
                route.append(written["path"][-1])
                feedback = written.get("feedback")
                note = f"   feedback: {feedback}" if feedback else ""
                print(f"[supervisor] -> {route[-1]}{note}")
            elif node_name != "writer":
                for field, value in written.items():
                    print(f"[{node_name}] wrote {field}:\n{value}\n")
    print("Route:", " -> ".join(route))


both = ["nutrition", "cost"]

# 1. The feedback path: the first nutrition report leaves out the per-serving number.
run("Feedback path",
    supervisor_answers=[
        Decision(needed=both, next="nutrition"),
        Decision(needed=both, next="nutrition", feedback="Add the calories per serving."),
        Decision(needed=both, next="cost"),
        Decision(needed=both, next="finish"),
    ],
    nutrition_reports=[
        "The soup has 1481.2 kcal in total.",
        "The soup has 1481.2 kcal in total, or 370.30 kcal per serving.",
    ])

# 2. The cap: a supervisor that is never satisfied keeps sending nutrition back.
run("A supervisor that's never satisfied",
    supervisor_answers=[Decision(needed=both, next="nutrition",
                                 feedback="Not good enough yet. Try again.")],
    nutrition_reports=["The soup has 1481.2 kcal in total, or 370.30 kcal per serving."])

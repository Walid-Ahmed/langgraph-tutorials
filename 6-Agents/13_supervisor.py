# 13_supervisor.py: a supervisor that picks the next specialist and checks each report (Chapter 8, Listings 8.7 and 8.8).
# A nutrition agent and a cost agent report back to the supervisor; a writer saves a recipe card to logs/recipe_card.txt.
# Needs OPENAI_API_KEY in .env. Calories and prices are sample numbers in PANTRY. Run from the repository root:
#   python "6-Agents/13_supervisor.py"

from operator import add
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from pydantic import BaseModel, Field

load_dotenv()

MODEL = "openai:gpt-4o-mini"
MAX_WORKER_RUNS = 4          # two specialists, one retry each, then we stop
RECIPE_CARD_FILE = Path(__file__).resolve().parent / "logs" / "recipe_card.txt"

REQUESTS = [
    ("I'm making lentil soup for 4 people: 300 g red lentils, 200 g carrots, "
     "150 g onion and 30 g olive oil. How many calories and what cost per serving?"),
    "How many calories per serving in 300 g red lentils and 30 g olive oil, for 2 people?",
]

# Sample data, so the example needs no food or grocery API.
PANTRY = {
    "red lentils": {"kcal_per_100g": 358, "cad_per_kg": 4.50},
    "carrots":     {"kcal_per_100g": 41,  "cad_per_kg": 2.20},
    "onion":       {"kcal_per_100g": 40,  "cad_per_kg": 2.00},
    "olive oil":   {"kcal_per_100g": 884, "cad_per_kg": 14.00},
}


def _unknown_ingredient(ingredient: str) -> str:
    # Returned as text, not raised: the model can read it and correct itself.
    return f"Unknown ingredient {ingredient!r}. Known ingredients: {', '.join(PANTRY)}."


# The tools: each specialist gets only the ones for its part
@tool
def get_calories(ingredient: str, grams: float) -> str:
    """Get the calories (kcal) in a given weight of one ingredient."""
    item = PANTRY.get(ingredient.strip().lower())
    if item is None:
        return _unknown_ingredient(ingredient)
    return f"{grams:g} g {ingredient}: {item['kcal_per_100g'] * grams / 100:.1f} kcal"


@tool
def get_price(ingredient: str, grams: float) -> str:
    """Get the price in CAD of a given weight of one ingredient."""
    item = PANTRY.get(ingredient.strip().lower())
    if item is None:
        return _unknown_ingredient(ingredient)
    return f"{grams:g} g {ingredient}: {item['cad_per_kg'] * grams / 1000:.2f} CAD"


@tool
def add_numbers(amounts: list[float]) -> float:
    """Add a list of numbers and return the total. Use this instead of mental arithmetic."""
    return round(sum(amounts), 2)


@tool
def per_serving(total: float, servings: int) -> str:
    """Divide a total by the number of servings."""
    if servings <= 0:
        return "servings must be a positive whole number."
    return f"{total / servings:.2f}"


# The specialists: two create_agent graphs, as in 11_parallel_subgraphs.py
nutrition_agent = create_agent(
    model=MODEL,
    tools=[get_calories, add_numbers, per_serving],
    system_prompt=("You are a nutrition specialist. Report only calories: look up each "
                   "ingredient, add them with add_numbers, and give the total and the "
                   "calories per serving in at most three sentences. Never guess a number."),
)

cost_agent = create_agent(
    model=MODEL,
    tools=[get_price, add_numbers, per_serving],
    system_prompt=("You are a grocery cost specialist. Report only cost: look up each "
                   "ingredient, add the prices with add_numbers, and give the total and the "
                   "cost per serving in CAD in at most three sentences. Never guess a number."),
)


# The supervisor's decision, as structured output
class Decision(BaseModel):
    """The supervisor's choice of what happens next."""
    needed: list[Literal["nutrition", "cost"]] = Field(
        description="The reports the request asks for: 'nutrition' if it asks about "
                    "calories, 'cost' if it asks about price. Leave out the other.")
    next: Literal["nutrition", "cost", "finish"] = Field(
        description="The specialist to run next, or 'finish' when every report "
                    "the request needs is acceptable.")
    feedback: str = Field(
        default="",
        description="When sending a specialist back to redo its report, what to "
                    "fix. Empty on a specialist's first run.")


# The reply is parsed into a Decision, so `next` can only be one of the three
# values above.
supervisor_llm = init_chat_model(MODEL, temperature=0).with_structured_output(Decision)
writer_llm = init_chat_model(MODEL, temperature=0)    # no tools: it only writes

SUPERVISOR_PROMPT = """You supervise two specialists for cooking questions.

- nutrition: reports total calories and calories per serving
- cost: reports total cost and cost per serving

Decide what happens next:
1. List in `needed` only the reports the request asks for, and run only those.
2. A report is acceptable when it answers its part of the request and gives a
   per-serving number.
3. If a report is missing or wrong, send that specialist back with feedback
   that says exactly what to fix.
4. When every needed report is acceptable, choose finish.

Request:
{request}

Nutrition report:
{nutrition_report}

Cost report:
{cost_report}
"""


# The parent state: no `messages` key, one writer per report field
class KitchenState(TypedDict, total=False):    # total=False: every field may be missing until a node writes it
    request: str             # set by the caller; everyone reads it
    nutrition_report: str    # written only by the nutrition node
    cost_report: str         # written only by the cost node
    needed: list[str]        # fixed by the supervisor's first decision
    feedback: str            # written by the supervisor for the next specialist
    worker_runs: int         # how many specialist runs so far (the loop cap)
    path: Annotated[list[str], add]    # the supervisor's choices, in order
    final_answer: str        # written only by the writer node


# The nodes
def supervisor_node(state: KitchenState) -> Command[Literal["nutrition", "cost", "writer"]]:
    """Check the reports so far and choose the next hop."""
    worker_runs = state.get("worker_runs", 0)
    if worker_runs >= MAX_WORKER_RUNS:
        # Code, not the prompt, guarantees the loop ends.
        return Command(goto="writer", update={"path": ["writer (run limit reached)"]})

    prompt = SUPERVISOR_PROMPT.format(
        request=state["request"],
        nutrition_report=state.get("nutrition_report", "(none yet)"),
        cost_report=state.get("cost_report", "(none yet)"),
    )
    decision = supervisor_llm.invoke(prompt)
    # The first decision fixes which reports the request needs. From then on,
    # code holds the supervisor to it: an unneeded specialist never runs.
    needed = state.get("needed") or decision.needed
    next_hop, feedback = decision.next, decision.feedback
    if next_hop != "finish" and next_hop not in needed:
        missing = [name for name in needed if not state.get(f"{name}_report")]
        next_hop, feedback = (missing[0], "") if missing else ("finish", "")
    if next_hop == "finish":
        return Command(goto="writer", update={"needed": needed, "path": ["writer"]})

    # feedback is overwritten on every hop, so a specialist never receives
    # feedback that was meant for the other one.
    return Command(
        goto=next_hop,
        update={"needed": needed,
                "feedback": feedback,
                "worker_runs": worker_runs + 1,
                "path": [next_hop]},
    )


def run_specialist(agent, state: KitchenState, report_field: str) -> dict:
    """Run one specialist and return its final answer as one state field."""
    task = f"Request:\n{state['request']}"
    previous_report = state.get(report_field)
    if previous_report and state.get("feedback"):
        # A retry: show the specialist its own report and what to fix.
        task += (f"\n\nYour previous report:\n{previous_report}"
                 f"\n\nThe supervisor asked you to fix this:\n{state['feedback']}")
    agent_input = {"messages": [HumanMessage(task)]}
    result = agent.invoke(agent_input)
    # Only the conclusion crosses back; the tool calls stay inside the agent.
    return {report_field: result["messages"][-1].content}


def nutrition_node(state: KitchenState) -> dict:
    return run_specialist(nutrition_agent, state, "nutrition_report")


def cost_node(state: KitchenState) -> dict:
    return run_specialist(cost_agent, state, "cost_report")


def writer_node(state: KitchenState) -> dict:
    """Merge the reports into a recipe card and save it."""
    prompt = (f"Request:\n{state['request']}\n\n"
              f"Nutrition report:\n{state.get('nutrition_report', '(not requested)')}\n\n"
              f"Cost report:\n{state.get('cost_report', '(not requested)')}\n\n"
              "Write a short recipe card that answers the request, using only "
              "the reports above. Do not mention the specialists.")
    reply = writer_llm.invoke(prompt)
    final_answer = reply.content
    # The file name is fixed in code; the model only supplies the text.
    RECIPE_CARD_FILE.parent.mkdir(exist_ok=True)
    RECIPE_CARD_FILE.write_text(final_answer, encoding="utf-8")
    return {"final_answer": final_answer}


# The wiring: a hub and its spokes
builder = StateGraph(KitchenState)
builder.add_node("supervisor", supervisor_node)
builder.add_node("nutrition", nutrition_node)
builder.add_node("cost", cost_node)
builder.add_node("writer", writer_node)

builder.add_edge(START, "supervisor")
builder.add_edge("nutrition", "supervisor")    # every specialist reports back
builder.add_edge("cost", "supervisor")
builder.add_edge("writer", END)
# No edge out of supervisor: its Command decides (nutrition, cost, or writer).
graph = builder.compile()


for request in REQUESTS:
    print(f"\nRequest: {request}\n")
    initial_state = {"request": request}
    route = ["supervisor"]
    # stream_mode="updates" shows which node wrote which field, step by step.
    for update in graph.stream(initial_state, stream_mode="updates"):
        for node_name, written in update.items():
            if node_name == "supervisor":
                route.append(written["path"][-1])
                feedback = written.get("feedback")
                note = f"   feedback: {feedback}" if feedback else ""
                print(f"[supervisor] -> {route[-1]}{note}")
            else:
                for field, value in written.items():
                    print(f"[{node_name}] wrote {field}:\n{value}\n")
    print("Route:", " -> ".join(route))
    if route[-1].startswith("writer"):    # no card unless the writer ran
        print(f"Recipe card saved to {RECIPE_CARD_FILE}")

# ex8_8_wedding_planner.py: a supervisor plans a wedding with three specialists (Chapter 8, Exercise 8.8).
# A guest-list agent counts the RSVPs, a venue agent finds halls that fit, and a budget agent
# prices them against the couple's limit. The supervisor picks who runs next; code makes sure
# no specialist runs before the reports it depends on exist. Built on 6-Agents/13_supervisor.py.
# Idea inspired by a community project by abdo7820 on GitHub; all code here is the book's own.
# Needs OPENAI_API_KEY in .env. RSVPs, venues and prices are sample numbers. Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex8_8_wedding_planner.py"

from operator import add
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
MAX_WORKER_RUNS = 6          # three specialists, one retry each, then we stop

REQUEST = ("Nadia and Tom are getting married in June. Count everyone on our RSVP list "
           "who said yes or maybe, find the venues that can hold them, and tell us which "
           "ones keep the venue and catering under 18,000 CAD.")

# Sample data, so the example needs no RSVP or booking service.
RSVPS = {
    "family":     {"yes": 41, "maybe": 5, "no": 3},
    "friends":    {"yes": 38, "maybe": 7, "no": 6},
    "colleagues": {"yes": 19, "maybe": 2, "no": 9},
}

VENUES = {
    "Garden Pavilion":  {"capacity": 90,  "rental_cad": 3500,  "catering_per_guest_cad": 85},
    "Riverside Hall":   {"capacity": 140, "rental_cad": 6000,  "catering_per_guest_cad": 95},
    "Old Mill Loft":    {"capacity": 120, "rental_cad": 4800,  "catering_per_guest_cad": 110},
    "Harbour Ballroom": {"capacity": 250, "rental_cad": 12000, "catering_per_guest_cad": 120},
}


# The tools: each specialist gets only the ones for its part
@tool
def get_rsvp_counts() -> dict:
    """Get the RSVP counts (yes, maybe, no) for every group on the guest list."""
    return RSVPS


@tool
def add_numbers(amounts: list[float]) -> float:
    """Add a list of numbers and return the total. Use this instead of mental arithmetic."""
    return round(sum(amounts), 2)


@tool
def find_venues(min_capacity: int) -> str:
    """List the venues that can hold at least min_capacity guests, with their capacity."""
    fits = [f"{name} (holds {v['capacity']})" for name, v in VENUES.items()
            if v["capacity"] >= min_capacity]
    return ", ".join(fits) if fits else f"No venue holds {min_capacity} guests."


@tool
def venue_cost(venue: str, guests: int) -> str:
    """Get the venue rental plus catering cost in CAD for a number of guests."""
    item = VENUES.get(venue.strip())
    if item is None:
        # Returned as text, not raised: the model can read it and correct itself.
        return f"Unknown venue {venue!r}. Known venues: {', '.join(VENUES)}."
    total = item["rental_cad"] + item["catering_per_guest_cad"] * guests
    return f"{venue} for {guests} guests: {total:,} CAD"


# The specialists: three create_agent graphs
guest_list_agent = create_agent(
    model=MODEL,
    tools=[get_rsvp_counts, add_numbers],
    system_prompt=("You manage a wedding guest list. Your only job is the guest count: get the "
                   "RSVP counts, add the yes and maybe answers with add_numbers, and report the "
                   "number of guests to plan for in one sentence. Other specialists handle "
                   "venues and costs, so don't mention them or ask for them. Never guess a number."),
)

venue_agent = create_agent(
    model=MODEL,
    tools=[find_venues],
    system_prompt=("You find wedding venues. Your only job is capacity: use the guest count "
                   "you are given with find_venues and list the venues that fit, in one or two "
                   "sentences. Another specialist handles costs, so don't mention them or ask "
                   "for them. If you are not given a guest count, say so instead of guessing."),
)

budget_agent = create_agent(
    model=MODEL,
    tools=[venue_cost],
    system_prompt=("You check a wedding budget. For each venue you are given, get its cost "
                   "for the guest count with venue_cost, then say which venues stay under "
                   "the budget in the request, in at most three sentences. Never guess a number."),
)


# The supervisor's decision, as structured output
class Decision(BaseModel):
    """The supervisor's choice of what happens next."""
    next: Literal["guest_list", "venue", "budget", "finish"] = Field(
        description="The specialist to run next, or 'finish' when all three reports "
                    "are acceptable.")
    feedback: str = Field(
        default="",
        description="When sending a specialist back to redo its report, what to fix. "
                    "Empty on a specialist's first run.")


supervisor_llm = init_chat_model(MODEL, temperature=0).with_structured_output(Decision)
writer_llm = init_chat_model(MODEL, temperature=0)    # no tools: it only writes

SUPERVISOR_PROMPT = """You supervise three specialists who plan a wedding.

- guest_list: reports how many guests to plan for
- venue: reports which venues can hold that many guests
- budget: reports which of those venues stay under the budget

Decide what happens next:
1. A report is acceptable when it answers its part of the request with numbers.
2. If a report is missing or wrong, run or send back that specialist, with
   feedback that says exactly what to fix.
3. When all three reports are acceptable, choose finish.

Request:
{request}

Guest list report:
{guest_list_report}

Venue report:
{venue_report}

Budget report:
{budget_report}
"""

# Which reports each specialist needs before it can do its job.
NEEDS_FIRST = {
    "guest_list": [],
    "venue": ["guest_list"],
    "budget": ["guest_list", "venue"],
}
ENFORCE_ORDER = True    # ex8_8_break_the_order.py sets this to False to watch the order break


# The parent state: one writer per report field
class WeddingState(TypedDict, total=False):    # total=False: fields may be missing until written
    request: str              # set by the caller; everyone reads it
    guest_list_report: str    # written only by the guest_list node
    venue_report: str         # written only by the venue node
    budget_report: str        # written only by the budget node
    feedback: str             # written by the supervisor for the next specialist
    worker_runs: int          # how many specialist runs so far (the loop cap)
    path: Annotated[list[str], add]    # the supervisor's choices, in order
    final_answer: str         # written only by the writer node


# The nodes
def supervisor_node(state: WeddingState) -> Command[Literal["guest_list", "venue", "budget", "writer"]]:
    """Check the reports so far and choose the next hop."""
    worker_runs = state.get("worker_runs", 0)
    if worker_runs >= MAX_WORKER_RUNS:
        # Code, not the prompt, guarantees the loop ends.
        return Command(goto="writer", update={"path": ["writer (run limit reached)"]})

    prompt = SUPERVISOR_PROMPT.format(
        request=state["request"],
        guest_list_report=state.get("guest_list_report", "(none yet)"),
        venue_report=state.get("venue_report", "(none yet)"),
        budget_report=state.get("budget_report", "(none yet)"),
    )
    decision = supervisor_llm.invoke(prompt)
    next_hop, feedback = decision.next, decision.feedback

    if next_hop == "finish":
        missing = [name for name in NEEDS_FIRST if not state.get(f"{name}_report")]
        if not missing:
            return Command(goto="writer", update={"path": ["writer"]})
        next_hop, feedback = missing[0], ""     # can't finish with a report missing
    elif ENFORCE_ORDER:
        # Code holds the order: a specialist never runs before the reports it needs.
        not_ready = [name for name in NEEDS_FIRST[next_hop] if not state.get(f"{name}_report")]
        if not_ready:
            next_hop, feedback = not_ready[0], ""

    return Command(
        goto=next_hop,
        update={"feedback": feedback,
                "worker_runs": worker_runs + 1,
                "path": [next_hop]},
    )


def run_specialist(agent, name: str, state: WeddingState) -> dict:
    """Run one specialist with the reports it depends on, and return its answer as one field."""
    report_field = f"{name}_report"
    task = f"Request:\n{state['request']}"
    for earlier in NEEDS_FIRST[name]:
        # The handoff: earlier specialists' answers travel through the state.
        label = earlier.replace("_", " ").capitalize()
        task += f"\n\n{label} report:\n{state[f'{earlier}_report']}"
    previous_report = state.get(report_field)
    if previous_report and state.get("feedback"):
        # A retry: show the specialist its own report and what to fix.
        task += (f"\n\nYour previous report:\n{previous_report}"
                 f"\n\nThe supervisor asked you to fix this:\n{state['feedback']}")
    agent_input = {"messages": [HumanMessage(task)]}
    result = agent.invoke(agent_input)
    # Only the conclusion crosses back; the tool calls stay inside the agent.
    return {report_field: result["messages"][-1].content}


def guest_list_node(state: WeddingState) -> dict:
    return run_specialist(guest_list_agent, "guest_list", state)


def venue_node(state: WeddingState) -> dict:
    return run_specialist(venue_agent, "venue", state)


def budget_node(state: WeddingState) -> dict:
    return run_specialist(budget_agent, "budget", state)


def writer_node(state: WeddingState) -> dict:
    """Merge the three reports into a short plan for the couple."""
    prompt = (f"Request:\n{state['request']}\n\n"
              f"Guest list report:\n{state.get('guest_list_report', '(missing)')}\n\n"
              f"Venue report:\n{state.get('venue_report', '(missing)')}\n\n"
              f"Budget report:\n{state.get('budget_report', '(missing)')}\n\n"
              "Write a short plain-text note to the couple that answers the request, "
              "using only the reports above. Do not mention the specialists. "
              "Sign it 'Your wedding planner'; never use placeholders such as [Your Name].")
    reply = writer_llm.invoke(prompt)
    return {"final_answer": reply.content}


# The wiring: a hub and three spokes
builder = StateGraph(WeddingState)
builder.add_node("supervisor", supervisor_node)
builder.add_node("guest_list", guest_list_node)
builder.add_node("venue", venue_node)
builder.add_node("budget", budget_node)
builder.add_node("writer", writer_node)

builder.add_edge(START, "supervisor")
builder.add_edge("guest_list", "supervisor")    # every specialist reports back
builder.add_edge("venue", "supervisor")
builder.add_edge("budget", "supervisor")
builder.add_edge("writer", END)
# No edge out of supervisor: its Command decides.
graph = builder.compile()


if __name__ == "__main__":
    print(f"Request: {REQUEST}\n")
    initial_state = {"request": REQUEST}
    route = ["supervisor"]
    final_answer = ""
    # stream_mode="updates" shows which node wrote which field, step by step.
    for update in graph.stream(initial_state, stream_mode="updates"):
        for node_name, written in update.items():
            if node_name == "supervisor":
                route.append(written["path"][-1])
                feedback = written.get("feedback")
                note = f"   feedback: {feedback}" if feedback else ""
                print(f"[supervisor] -> {route[-1]}{note}")
            elif node_name == "writer":
                final_answer = written["final_answer"]
            else:
                for field, value in written.items():
                    print(f"[{node_name}] wrote {field}:\n{value}\n")
    print("Route:", " -> ".join(route))
    print(f"\nPlan for the couple:\n{final_answer}")

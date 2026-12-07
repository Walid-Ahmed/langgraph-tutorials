# Run from the repository root:
#   python "Exercise-Solutions/11-guardrails/ex2_watch_the_layers.py"
#
# Exercise 15.2 — Watch the layers in a trace (Appendix B, Listing B.33)
#
# What it does:
#   Builds Listing 15.9's healthcare assistant (four guardrails, cheapest first)
#   and sends it the exercise's three requests, each on its own thread. After
#   each run it prints what the stored state shows: whether the run paused for
#   approval, the user message as the model saw it, and whether the disclaimer
#   was added. With LangSmith tracing on, the same three runs appear as traces.
#
# What it demonstrates:
#   - the diabetes question passes all four layers and gets the disclaimer
#   - the email is already [REDACTED_EMAIL] in the stored history, so the model
#     never saw the address
#   - the booking request stops inside the tool call: the result carries
#     __interrupt__ with the exact book_appointment call proposed
#
# Prerequisites: OPENAI_API_KEY in the repository-root .env file. For traces,
#   also LANGSMITH_API_KEY and LANGSMITH_TRACING=true (as in Chapter 13).
#
# Expected output (wording varies): three blocks. Request 1: no pause, the
#   disclaimer added. Request 2: "[REDACTED_EMAIL]" in the stored message.
#   Request 3: paused for approval, with the proposed book_appointment arguments.

from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    HumanInTheLoopMiddleware,
    PIIMiddleware,
    hook_config,
)
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.runtime import Runtime

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
model = ChatOpenAI(model="gpt-4o-mini", temperature=0)


# ---- Listing 15.9, unchanged -------------------------------------------------
class HealthcareSafetyFilter(AgentMiddleware):
    """Block non-medical or harmful requests in a healthcare context."""

    BLOCKED_TOPICS = ["drug synthesis", "self-harm", "suicide method", "weapon", "hack"]

    @hook_config(can_jump_to=["end"])
    def before_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        if not state["messages"]:
            return None
        newest = next((m for m in reversed(state["messages"]) if m.type == "human"), None)
        if newest is None:
            return None
        content = newest.content.lower()
        for topic in self.BLOCKED_TOPICS:
            if topic in content:
                return {
                    "messages": [{
                        "role": "assistant",
                        "content": (
                            "I'm a healthcare assistant and can only help with "
                            "medical questions, appointments, and health information. "
                            "If you're in crisis, please call 112 or your local "
                            "emergency number."
                        ),
                    }],
                    "jump_to": "end",
                }
        return None


class MedicalOutputValidator(AgentMiddleware):
    """Ensure every response carries a medical disclaimer."""

    DISCLAIMER = ("\n\nThis is general health information, not medical advice. "
                  "Please consult a qualified healthcare professional.")

    @hook_config(can_jump_to=["end"])
    def after_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        if not state["messages"]:
            return None
        last_message = state["messages"][-1]
        if not isinstance(last_message, AIMessage):
            return None
        if "medical advice" not in last_message.content.lower():
            last_message.content += self.DISCLAIMER
        return None


@tool
def search_symptoms(symptoms: str) -> str:
    """Search for information about medical symptoms."""
    return f"Symptom information for: {symptoms}. Please consult a doctor for diagnosis."


@tool
def book_appointment(patient_name: str, date: str, doctor: str) -> str:
    """Book a medical appointment."""
    return f"Appointment booked for {patient_name} with Dr. {doctor} on {date}"


@tool
def get_medication_info(medication: str) -> str:
    """Get information about a medication."""
    return f"General info about {medication}. Always follow your doctor's prescription."


healthcare_bot = create_agent(
    model=model,
    tools=[search_symptoms, book_appointment, get_medication_info],
    middleware=[
        HealthcareSafetyFilter(),
        PIIMiddleware("email", strategy="redact", apply_to_input=True),
        PIIMiddleware("credit_card", strategy="mask", apply_to_input=True),
        HumanInTheLoopMiddleware(interrupt_on={
            "book_appointment": True,
            "search_symptoms": False,
            "get_medication_info": False,
        }),
        MedicalOutputValidator(),
    ],
    checkpointer=InMemorySaver(),
    system_prompt=(
        "You are a helpful healthcare assistant. You can search for symptoms, "
        "medication information, and help book appointments. Always be empathetic "
        "and remind users to consult a doctor for diagnosis."
    ),
)
# ------------------------------------------------------------------------------

requests = [
    "What are symptoms of Type 2 Diabetes?",
    "My email is maya.patient@example.com. What can I take for a mild headache?",
    "Please book me an appointment with Dr. Sharma on Friday at 10:00. My name is Maya Hassan.",
]

for number, text in enumerate(requests, 1):
    config = {"configurable": {"thread_id": f"exercise-15-2-request-{number}"}}
    initial_state = {"messages": [{"role": "user", "content": text}]}
    result = healthcare_bot.invoke(initial_state, config=config)

    print("=" * 70)
    print(f"Request {number}: {text}")
    stored_user_message = next(m for m in result["messages"] if m.type == "human")
    print(f"  user message as stored : {stored_user_message.content}")
    tools_called = [call["name"] for m in result["messages"] for call in getattr(m, "tool_calls", [])]
    print(f"  tools the model called : {tools_called or 'none'}")
    if "__interrupt__" in result:
        for action in result["__interrupt__"][0].value["action_requests"]:
            print(f"  PAUSED for approval    : {action['name']}({action['args']})")
    else:
        reply = result["messages"][-1].content
        print(f"  disclaimer added       : {'not medical advice' in reply}")
        print(f"  reply (start)          : {reply[:90]!r}")

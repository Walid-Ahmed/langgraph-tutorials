# 04b_orchestrator_hr_email.py: orchestrator-workers on a real task (Chapter 5, section 5.5).
# A model splits an employee's email into its questions, one worker per question answers it
# from the handbook, and a last node writes one reply.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "5-Workflows/04b_orchestrator_hr_email.py"

import sys
from operator import add
from pathlib import Path
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, Field

sys.path.append(str(Path(__file__).resolve().parents[1]))   # rag_index.py is at the repo root
from rag_index import build_vectorstore  # noqa: E402

load_dotenv()
DOCS_DIR = Path(__file__).resolve().parent / "data"     # the HR handbook from section 5.2
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
vectorstore = build_vectorstore(DOCS_DIR)               # built once, read by every worker


class Questions(BaseModel):                 # the orchestrator's plan, as structured output (5.3)
    questions: list[str] = Field(
        description="Each separate question in the email, rewritten so it makes sense on its own"
    )


class EmailState(TypedDict):
    email: str
    questions: list[str]                    # written once, by plan_questions
    answers: Annotated[list[str], add]      # every worker appends one answer
    reply: str                              # written once, by write_reply


class QuestionState(TypedDict):
    question: str                           # a worker sees only its own question


def plan_questions(state: EmailState) -> dict:
    # The orchestrator: a model reads the email and decides the pieces.
    planner = llm.with_structured_output(Questions)
    prompt = f"List the separate questions in this employee email:\n\n{state['email']}"
    plan = planner.invoke(prompt)
    return {"questions": plan.questions}


def dispatch(state: EmailState) -> list[Send]:
    # One Send per question the orchestrator found.
    return [Send("answer_question", {"question": question}) for question in state["questions"]]


def answer_question(state: QuestionState) -> dict:
    # The worker: section 5.2's retrieve-then-generate, for one question.
    docs = vectorstore.similarity_search(state["question"], k=2)
    context = "\n\n".join(doc.page_content for doc in docs)
    prompt = f"""
    Answer the question in one or two sentences, using only the handbook text.
    If the text is not enough, say so.

    Question: {state["question"]}

    Handbook text:
    {context}
    """
    answer = llm.invoke(prompt).content
    return {"answers": [f"Q: {state['question']}\nA: {answer}"]}


def write_reply(state: EmailState) -> dict:
    # The final step: one reply built from all the workers' answers.
    notes = "\n\n".join(state["answers"])
    prompt = f"""
    Write a short, friendly reply from the People Team to this employee email.
    Use only the answers below, one short paragraph per question. Sign it "People Team".
    Reply with the email body only, with no subject line.

    Email:
    {state["email"]}

    Answers:
    {notes}
    """
    return {"reply": llm.invoke(prompt).content}


builder = StateGraph(EmailState)
builder.add_node("plan_questions", plan_questions)
builder.add_node("answer_question", answer_question)
builder.add_node("write_reply", write_reply)
builder.add_edge(START, "plan_questions")
builder.add_conditional_edges("plan_questions", dispatch, ["answer_question"])
builder.add_edge("answer_question", "write_reply")      # write_reply waits for every worker
builder.add_edge("write_reply", END)
graph = builder.compile()

emails = [
    "Hi, how many vacation days do I get? Also, can I work from Spain for five weeks "
    "this summer, and does the wellbeing allowance cover my gym membership? Thanks, Dana",
    "Hello, can I expense a taxi home after a late client dinner? Omar",
]
for email in emails:
    initial_state = {"email": email, "questions": [], "answers": [], "reply": ""}
    result = graph.invoke(initial_state)
    print(f"Email: {email}")
    print(f"Workers started: {len(result['questions'])}")
    for question in result["questions"]:
        print(f"  - {question}")
    print(f"\n{result['reply']}\n")
    print("-" * 60)

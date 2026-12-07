# Run from the repository root:
#   python "Exercise-Solutions/5-workflows/ex3b_router_rag_bonus.py"
#
# Exercise 5.4, bonus — route handbook questions to the RAG chain (Appendix B, Listing B.16)
#
# What it does:
#   The structured router of ex3_structured_router.py gets a fourth label,
#   "policy", for questions about Brightleaf's own rules. Those go to the two
#   RAG nodes of Listing 5.3 (retrieve, then generate) instead of an answer node.
#
# What it demonstrates:
#   - every node an edge points at must be registered with add_node first;
#     the RAG nodes join the graph like any other node
#   - a mapping dict lets a label lead to a node with a different name
#     ("policy" -> "retrieve"), so the graph, not the model, decides
#     WHETHER to search the handbook
#
# Prerequisites: OPENAI_API_KEY in the repository-root .env file (chat model + embeddings).
#
# Expected output (representative; the routes should match):
#   'What year did the Berlin Wall fall?'           -> factual
#   'Write a limerick about Mondays.'               -> creative
#   'Why does my Python loop skip items?'           -> technical
#   'How many sick days does Brightleaf pay for?'   -> policy (searched the handbook)
#   then the policy answer, which should mention 15 sick days

import sys
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(REPO_ROOT))                      # util.py and rag_index.py are at the repo root
from rag_index import build_vectorstore  # noqa: E402
from util import plot_graph  # noqa: E402

load_dotenv(REPO_ROOT / ".env")

llm = ChatOpenAI(model="gpt-4o", temperature=0)
vectorstore = build_vectorstore(REPO_ROOT / "5-Workflows" / "data")   # the Brightleaf handbook


class Route(BaseModel):
    category: Literal["factual", "creative", "technical", "policy"] = Field(
        description="factual = look-up questions; creative = writing requests; "
                    "technical = programming or engineering questions; "
                    "policy = questions about Brightleaf's own rules for employees "
                    "(leave, expenses, benefits, remote work)")


router_llm = llm.with_structured_output(Route)


class State(TypedDict):
    question: str
    category: str
    retrieved: str      # written by retrieve, only on the policy path
    answer: str


ANSWER_PROMPTS = {
    "factual": "Answer this factual question concisely and accurately:",
    "creative": "Answer this request imaginatively and creatively:",
    "technical": "Answer this technical question with precise detail and, if helpful, code:",
}


def make_answer_node(name: str):
    def answer(state: State) -> dict:
        reply = llm.invoke(f"{ANSWER_PROMPTS[name]}\n\n{state['question']}")
        return {"answer": reply.content}
    return answer


def classify(state: State) -> dict:
    return {"category": router_llm.invoke(state["question"]).category}


def route(state: State) -> str:
    return state["category"]


# The two RAG nodes of Listing 5.3.
def retrieve(state: State) -> dict:
    docs = vectorstore.similarity_search(state["question"], k=3)
    text = "\n\n".join(f"[Chunk {i}]\n{doc.page_content}" for i, doc in enumerate(docs, 1))
    return {"retrieved": text}


def generate(state: State) -> dict:
    prompt = ("Answer the question using only the retrieved context. "
              "If the context is not enough, say so.\n\n"
              f"Question: {state['question']}\n\nContext:\n{state['retrieved']}")
    return {"answer": llm.invoke(prompt).content}


def main() -> None:
    builder = StateGraph(State)
    builder.add_node("classify", classify)
    for name in ("factual", "creative", "technical"):
        builder.add_node(name, make_answer_node(name))
        builder.add_edge(name, END)
    builder.add_node("retrieve", retrieve)       # register the RAG nodes...
    builder.add_node("generate", generate)
    builder.add_edge("retrieve", "generate")     # ...and wire them as in Listing 5.3
    builder.add_edge("generate", END)

    builder.add_edge(START, "classify")
    # Label -> node. Three labels are node names; "policy" leads into the RAG chain.
    mapping = {"factual": "factual", "creative": "creative",
               "technical": "technical", "policy": "retrieve"}
    builder.add_conditional_edges("classify", route, mapping)

    app = builder.compile()
    plot_graph(app, "router_rag_bonus_graph.png", print_mermaid=False)

    for question in ["What year did the Berlin Wall fall?",
                     "Write a limerick about Mondays.",
                     "Why does my Python loop skip items?",
                     "How many sick days does Brightleaf pay for?"]:
        initial_state = {"question": question, "retrieved": ""}
        result = app.invoke(initial_state)
        searched = " (searched the handbook)" if result["retrieved"] else ""
        print(f"{repr(question):<47} -> {result['category']}{searched}")
    print("\nPolicy answer:", result["answer"])


if __name__ == "__main__":
    main()

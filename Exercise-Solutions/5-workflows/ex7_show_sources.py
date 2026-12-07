# ex7_show_sources.py: the RAG workflow that records what it retrieved and cites it (Chapter 5, Exercise 5.2; Appendix B, Listing B.13).
# Same two steps as 5-Workflows/01_rag_retrieve_generate.py, plus a `sources` field and
# a structured reply (answer, enough_context, used_chunks) from which code writes the
# "Sources:" line, so a citation can only name a chunk that was really retrieved.
# Needs OPENAI_API_KEY in .env (chat model and embeddings). Run from the repository root:
#   python "Exercise-Solutions/5-workflows/ex7_show_sources.py"

import sys
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(REPO_ROOT))                      # rag_index.py is at the repo root
from rag_index import build_vectorstore  # noqa: E402

load_dotenv()
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
vectorstore = build_vectorstore(REPO_ROOT / "5-Workflows" / "data")   # point it at your own notes to test


class RAGState(TypedDict):
    question: str
    context: list[str]
    sources: list[str]                   # new
    answer: str


class CitedAnswer(BaseModel):
    """The model's answer, plus which chunks it used, as data your code can check."""
    answer: str = Field(description="The answer, using only the context. Keep any condition "
                                    "the context attaches to a fact, such as who it applies to.")
    enough_context: bool = Field(description="False if the context does not answer the question.")
    used_chunks: list[int] = Field(description="Numbers of the chunks the answer relies on.")


cited_llm = llm.with_structured_output(CitedAnswer)


def retrieve(state: RAGState) -> dict:
    docs = vectorstore.similarity_search(state["question"], k=3)
    return {"context": [d.page_content for d in docs],
            "sources": [f"[Chunk {i}] {d.page_content[:60]}…" for i, d in enumerate(docs, 1)]}


def generate(state: RAGState) -> dict:
    numbered = "\n\n".join(f"[Chunk {i}]\n{c}" for i, c in enumerate(state["context"], 1))
    reply = cited_llm.invoke(
        "Answer ONLY from the context. If the context is not enough, say so plainly.\n\n"
        f"Context:\n{numbered}\n\nQuestion: {state['question']}")
    # The citations are built by code, not typed by the model: only chunks that were
    # really retrieved can appear, and a "not enough context" answer cites nothing.
    retrieved = range(1, len(state["context"]) + 1)
    used = sorted({n for n in reply.used_chunks if n in retrieved}) if reply.enough_context else []
    sources_line = ", ".join(f"[Chunk {n}]" for n in used) or "none"
    return {"answer": f"{reply.answer}\n\nSources: {sources_line}"}


builder = StateGraph(RAGState)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", END)
graph = builder.compile()

for question in ["How many vacation days do I get, and can I carry unused days into next year?",
                 "What is the capital of Australia?"]:      # the handbook doesn't cover this one
    initial_state = {"question": question, "context": [], "sources": [], "answer": ""}
    result = graph.invoke(initial_state)
    print(f"Q: {question}\n{result['answer']}")
    print("Retrieved:", *result["sources"], sep="\n  ")
    print()

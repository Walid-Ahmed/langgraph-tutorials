# 01_rag_retrieve_generate.py: RAG as a two-step workflow, retrieve then generate (Chapter 5, section 5.3).
# Builds a FAISS index from data/ once, then every question takes the same path. Not an agent.
# Needs OPENAI_API_KEY in .env (chat model and embeddings). Run from the repository root:
#   python "5-Workflows/01_rag_retrieve_generate.py"

import sys
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

sys.path.append(str(Path(__file__).resolve().parents[1]))   # rag_index.py is at the repo root
from rag_index import build_vectorstore  # noqa: E402

load_dotenv()
DOCS_DIR = Path(__file__).resolve().parent / "data"     # the folder of .txt files
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


class RAGState(TypedDict):
    question: str
    retrieved: str      # written by retrieve
    answer: str         # written by generate


def build_graph(vectorstore):
    def retrieve(state: RAGState) -> dict:
        # A lookup, not an LLM call: embed the question, return the 3 nearest chunks.
        docs = vectorstore.similarity_search(state["question"], k=3)
        if not docs:
            return {"retrieved": "No relevant documents found."}
        text = "\n\n".join(f"[Chunk {i + 1}]\n{doc.page_content}"
                           for i, doc in enumerate(docs))
        return {"retrieved": text}

    def generate(state: RAGState) -> dict:
        # The instruction that makes this RAG rather than "LLM plus trivia".
        prompt = f"""
        Answer the question using only the retrieved context.
        If the context is not enough, say so.

        Question: {state["question"]}

        Context:
        {state["retrieved"]}
        """
        return {"answer": llm.invoke(prompt).content}

    builder = StateGraph(RAGState)
    builder.add_node("retrieve", retrieve)
    builder.add_node("generate", generate)
    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "generate")
    builder.add_edge("generate", END)
    return builder.compile()


vectorstore = build_vectorstore(DOCS_DIR)     # phase 1: once
graph = build_graph(vectorstore)              # phase 2: the graph closes over it
question = "How many vacation days do I get, and can I carry unused days into next year?"
initial_state = {"question": question, "retrieved": "", "answer": ""}
result = graph.invoke(initial_state)
print(result["answer"])

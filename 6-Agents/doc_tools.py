# Shared tool for tutorial 6 (and book Chapters 7-8).
#
# search_docs searches the local FAISS index built by repo-root rag_index.py.
# It lives in its own module so that the single-round tools example
# (05_tools_single_round.py, Chapter 6) and the agent example
# (04_rag_as_tool.py, Chapter 7) use exactly the same tool.
#
# Nothing to run here directly; import make_search_tool from the examples.

import re
from pathlib import Path

from langchain_core.tools import tool
from pydantic import BaseModel, Field


# ---------------------------------------------------------
# 1. The tool's contract
#
# The model never sees the function body. It sees the tool name, the
# docstring, and this schema. Field descriptions tell it WHAT to pass;
# ge/le tell it the legal range, and Pydantic enforces that range before
# the search runs.
# ---------------------------------------------------------
class SearchDocsInput(BaseModel):
    query: str = Field(
        description="A focused search phrase, e.g. 'annual leave carry-over'. "
        "Rewrite the user's question into keywords; do not paste it verbatim."
    )
    k: int = Field(
        default=3, ge=1, le=5,
        description="How many passages to return (1-5; at least 3 always come back). "
        "Use more for broad questions.",
    )


# Policy codes such as HR-04 carry no meaning for an embedding model, so a
# vector search for "HR-04" can miss the very section that has it in its title.
POLICY_CODE = re.compile(r"\bHR-\d+\b", re.IGNORECASE)

# Models often ask for k=1, and the single nearest passage is often not the
# one that answers. Returning at least this many gives the model a fair chance.
MIN_PASSAGES = 3


# Flip to True (or let main() do it for Q4) to simulate a flaky vector store.
SIMULATE_OUTAGE = {"remaining_failures": 0}


def make_search_tool(vectorstore):
    """Build a search tool that closes over an already-built index."""
    # Same idea as Chapter 5: build the expensive index once, outside the graph,
    # and let the node (here, the tool) only read it.

    @tool(args_schema=SearchDocsInput, response_format="content_and_artifact")
    def search_docs(query: str, k: int = 3):
        """Search the Brightleaf Software employee handbook.

        Use this for questions about company policies: working hours, annual,
        sick and parental leave, remote work, expenses and travel, benefits,
        learning budget, equipment, conduct, or leaving the company. Do NOT use
        it for general knowledge, arithmetic, or current events.
        """
        if SIMULATE_OUTAGE["remaining_failures"] > 0:
            SIMULATE_OUTAGE["remaining_failures"] -= 1
            # A transient failure: raised, not returned, so RetryPolicy can retry it.
            raise ConnectionError("vector store temporarily unavailable")

        n = max(k, MIN_PASSAGES)
        docs = vectorstore.similarity_search(query, k=n)

        # Passages that contain a policy code from the query word for word
        # come first, then the vector results.
        codes = {code.upper() for code in POLICY_CODE.findall(query)}
        if codes:
            # FAISS keeps every passage in its docstore; _dict is that table.
            every_passage = vectorstore.docstore._dict.values()
            exact = [doc for doc in every_passage
                     if any(code in doc.page_content for code in codes)]
            docs = exact + [doc for doc in docs if doc not in exact]
            docs = docs[:max(n, len(exact))]
        if not docs:
            # "Nothing found" is an answer, not an exception: tell the model.
            return "No relevant passages found in the handbook.", []

        text = "\n\n".join(f"[Chunk {i + 1}]\n{doc.page_content}"
                           for i, doc in enumerate(docs))
        # The artifact never reaches the model; it is for your code (logging,
        # citations, UI) and survives as ToolMessage.artifact.
        sources = [{"chunk": i + 1,
                    "source": Path(doc.metadata.get("source", "?")).name,
                    "preview": doc.page_content[:60].replace("\n", " ")}
                   for i, doc in enumerate(docs)]
        return text, sources        # (content for the model, artifact for your code)

    return search_docs

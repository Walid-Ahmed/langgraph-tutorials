# tools.py: the Research Assistant's two tools, a local keyword search and a live web search (Chapter 13, Listing 13.10).
# Plain @tool objects with no tracing code; each call still shows up in LangSmith as a tool run.
# Needs SERPER_API_KEY in the environment before import. Not run directly; run_traced.py uses it. From 10-observability/:
#   python 04_research_assistant/run_traced.py

import re
from langchain_community.utilities import GoogleSerperAPIWrapper
from langchain_core.tools import tool

DOC_PATH = "data/llm_production_guide.txt"
serper = GoogleSerperAPIWrapper()                        # reads SERPER_API_KEY


@tool
def search_local_docs(query: str, top_k: int = 3) -> str:
    """Search the local LLM production guide by keyword overlap and return the best paragraphs."""
    text = open(DOC_PATH, encoding="utf-8").read()
    paragraphs = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 80]
    keywords = set(re.findall(r"\b\w{4,}\b", query.lower()))   # every word of 4+ letters, once

    # key=lambda p: ... scores each paragraph by how many keywords it contains; highest first.
    ranked = sorted(paragraphs, key=lambda p: sum(kw in p.lower() for kw in keywords), reverse=True)
    return "\n\n".join(ranked[:top_k]) if ranked else "No relevant local sections found."


@tool
def web_search(query: str) -> str:
    """Search the live web for recent information."""
    result = serper.run(query)
    return str(result)[:2500] if result else "No search results found."

# ex1_time_nodes.py: find the slow node without LangSmith, with a timing decorator (Chapter 13, Exercise 13.1; Appendix B, Listing B.23).
# Rebuilds the Research Assistant from 10-observability/04_research_assistant/graph.py
# with every node wrapped in timed(), runs it once, and prints the nodes slowest first.
# Needs OPENAI_API_KEY and SERPER_API_KEY in .env. Run from 10-observability/, like run_traced.py
# (the local search tool opens data/ relative to it):
#   python ../Exercise-Solutions/10-observability/ex1_time_nodes.py

import sys
import time
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / "10-observability" / ".env")   # before importing graph: its models
load_dotenv(REPO_ROOT / ".env")                         # and tools read their keys at import
sys.path.append(str(REPO_ROOT / "10-observability" / "04_research_assistant"))
from graph import (ResearchState, planner, document_reader, web_enricher,  # noqa: E402
                   synthesizer, report_writer)
from langgraph.graph import END, START, StateGraph  # noqa: E402

timings: dict[str, float] = {}


def timed(name):
    def wrap(fn):
        @wraps(fn)
        def inner(state):
            start = time.perf_counter()
            try:
                return fn(state)
            finally:
                timings[name] = timings.get(name, 0) + time.perf_counter() - start
        return inner
    return wrap


builder = StateGraph(ResearchState)
# The same five nodes as graph.py (Listing 13.11), each wrapped as it is registered:
for name, fn in [("planner", planner), ("document_reader", document_reader),
                  ("web_enricher", web_enricher), ("synthesizer", synthesizer),
                  ("report_writer", report_writer)]:
    builder.add_node(name, timed(name)(fn))

builder.add_edge(START, "planner")
builder.add_edge("planner", "document_reader")
builder.add_edge("document_reader", "web_enricher")
builder.add_edge("web_enricher", "synthesizer")
builder.add_edge("synthesizer", "report_writer")
builder.add_edge("report_writer", END)
graph = builder.compile()

config = {"configurable": {"thread_id": "timing-1"}}
initial_state = {"query": "What are the top LLM security risks?", "session_id": "timing-1", "steps_taken": []}
graph.invoke(initial_state, config)
for name, secs in sorted(timings.items(), key=lambda kv: -kv[1]):
    print(f"{name:<16} {secs:6.2f}s")

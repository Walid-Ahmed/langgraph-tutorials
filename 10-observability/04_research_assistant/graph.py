# graph.py: the five-node Research Assistant, a straight line with no tracing code (Chapter 13, Listing 13.10).
# START -> planner -> document_reader -> web_enricher -> synthesizer -> report_writer -> END.
# Needs OPENAI_API_KEY and SERPER_API_KEY in the environment before import. Not run directly. From 10-observability/:
#   python 04_research_assistant/run_traced.py

import operator
from typing import Annotated
from typing_extensions import TypedDict
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from tools import search_local_docs, web_search

planner_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
writer_llm = ChatOpenAI(model="gpt-4o", temperature=0)


class ResearchState(TypedDict):
    query: str
    refined_query: str
    doc_sections: str
    web_results: str
    consolidated_context: str
    final_report: str
    session_id: str
    steps_taken: Annotated[list[str], operator.add]


def planner(state: ResearchState) -> dict:
    prompt = f"Rewrite this question to be specific and searchable: {state['query']}"
    refined = planner_llm.invoke(prompt).content
    return {"refined_query": refined, "steps_taken": ["planner"]}


def document_reader(state: ResearchState) -> dict:
    tool_input = {"query": state["refined_query"]}
    sections = search_local_docs.invoke(tool_input)
    return {"doc_sections": sections, "steps_taken": ["document_reader"]}


def web_enricher(state: ResearchState) -> dict:
    tool_input = {"query": state["refined_query"]}
    results = web_search.invoke(tool_input)
    return {"web_results": results, "steps_taken": ["web_enricher"]}


def synthesizer(state: ResearchState) -> dict:
    context = f"LOCAL SOURCES:\n{state['doc_sections']}\n\nWEB SOURCES:\n{state['web_results']}"
    return {"consolidated_context": context, "steps_taken": ["synthesizer"]}


def report_writer(state: ResearchState) -> dict:
    prompt = (f"Question: {state['refined_query']}\n\nContext:\n{state['consolidated_context']}\n\n"
              "Write a concise, well-organized answer.")
    report = writer_llm.invoke(prompt).content
    return {"final_report": report, "steps_taken": ["report_writer"]}


builder = StateGraph(ResearchState)
for name, fn in [("planner", planner), ("document_reader", document_reader),
                  ("web_enricher", web_enricher), ("synthesizer", synthesizer),
                  ("report_writer", report_writer)]:
    builder.add_node(name, fn)

builder.add_edge(START, "planner")
builder.add_edge("planner", "document_reader")
builder.add_edge("document_reader", "web_enricher")
builder.add_edge("web_enricher", "synthesizer")
builder.add_edge("synthesizer", "report_writer")
builder.add_edge("report_writer", END)

graph = builder.compile()

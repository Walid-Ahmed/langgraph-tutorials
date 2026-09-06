# Observability with LangSmith

Code for Chapter 13 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY`, `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT`. Copy [`.env.example`](.env.example) to `.env` in this folder (the scripts fall back to the repository's top-level `.env`). `04_research_assistant/` and `03_multi_tool_agent/` can also use `SERPER_API_KEY` for web search. Install this folder's extras with `pip install -r requirements.txt`. The notebook needs Jupyter: `pip install notebook`.

| File | What it shows |
|---|---|
| [`langsmith_basics.ipynb`](langsmith_basics.ipynb) | The chapter's experiments: an auto-traced call, `@traceable`, tags and metadata, traced RAG, a two-tool agent. |
| [`01_langsmith_basic_tracing.py`](01_langsmith_basic_tracing.py) | The smallest traced graph: one node, one model call. |
| [`02_langsmith_traces_and_runs.py`](02_langsmith_traces_and_runs.py) | Two nodes in one trace, each with its own runs. |
| [`05_trace_first_tool_call.py`](05_trace_first_tool_call.py) | Chapter 6's Celsius tool call, traced. |
| [`06_trace_tool_error_retry.py`](06_trace_tool_error_retry.py) | A tool error and the model's retry, traced. |
| [`04_research_assistant/run_traced.py`](04_research_assistant/run_traced.py) | The five-node Research Assistant, run once as one trace. |
| [`03_multi_tool_agent/main.py`](03_multi_tool_agent/main.py) | An agent with a local document search and a web search, traced. |
| [`document_workflow/main.py`](document_workflow/main.py) | Optional: a five-node document pipeline, traced. |

Run from this folder:

```bash
cd 10-observability
python 01_langsmith_basic_tracing.py
python 04_research_assistant/run_traced.py
jupyter notebook langsmith_basics.ipynb
```

Then open [smith.langchain.com](https://smith.langchain.com) and pick your project to see the traces. `graph_entry.py` and `graph_viz.py` compile or draw the document pipeline without running it.

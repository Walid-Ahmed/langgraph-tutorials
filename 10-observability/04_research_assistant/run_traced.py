# run_traced.py: runs the Research Assistant once; LangSmith records it as one trace (Chapter 13, Listing 13.11).
# No tracing code: the five node runs and their model and tool runs appear because the LANGSMITH_* variables are set.
# Needs OPENAI_API_KEY, SERPER_API_KEY and the LANGSMITH_* variables in .env. Run from 10-observability/:
#   python 04_research_assistant/run_traced.py

from dotenv import load_dotenv

# Load .env before importing graph: its models and tools read their keys at import time.
load_dotenv()

from graph import graph

config = {"configurable": {"thread_id": "demo-1"}}
initial_state = {"query": "What are the top LLM security risks?", "session_id": "demo-1", "steps_taken": []}

result = graph.invoke(initial_state, config)
print(result["final_report"])

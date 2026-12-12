# LangGraph Tutorials

Companion code for the book *Hands-On LangGraph: Build, Trace, Evaluate, and Deploy AI Agents* by Walid Ahmed and Kerolos Yacoub. The explanations are in the book; this repository holds the runnable programs, with short notes on how to run them.

## Quick start

Python 3.10 or newer. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then fill in the keys you need
```

| Key | Needed for |
|---|---|
| `OPENAI_API_KEY` | Chapter 3 onward |
| `OPENWEATHER_API_KEY`, `TAVILY_API_KEY` | optional: live weather and web search in Chapters 6-8 |
| `LANGSMITH_API_KEY` | Chapters 13 and 14 |
| `DB_URI` | the PostgreSQL examples in Chapters 9 and 10 (set up once with [`13-Postgres-Setup/`](13-Postgres-Setup/README.md)) |

Run every script from the repository root unless its folder's README says otherwise. The first one is Listing 1.1:

```bash
python "1-Langgraph basics/hello_langgraph.py"
```

It prints `{'email': 'Lunch Tue?', 'kind': 'meeting'}`. To check your whole setup (Python, pinned versions, keys), run `python "Appendix-Code/A-setup/check_setup.py"`.

## Code for each chapter

Folder numbers follow the order the code was written, not the chapter numbers. Every listing caption in the book names its file.

| Book chapter | Code | Exercise solutions |
|---|---|---|
| 1. Why LangGraph? | [`1-Langgraph basics/hello_langgraph.py`](1-Langgraph%20basics/hello_langgraph.py) | pencil and paper, Appendix B |
| 2. Your First Graph | [`1-Langgraph basics/`](1-Langgraph%20basics/) | [`Exercise-Solutions/1-basics/`](Exercise-Solutions/1-basics/) |
| 3. State That Grows: Reducers and Chat History | [`2-Reducer/`](2-Reducer/), [`3_LLM_Messages/`](3_LLM_Messages/) | [`2-reducers/`](Exercise-Solutions/2-reducers/), [`3-llm-messages/`](Exercise-Solutions/3-llm-messages/) |
| 4. Conditional Edges | [`4-Conditional Edges/`](4-Conditional%20Edges/) | [`4-conditional-edges/`](Exercise-Solutions/4-conditional-edges/) |
| 5. Workflow Patterns | [`5-Workflows/`](5-Workflows/) | [`5-workflows/`](Exercise-Solutions/5-workflows/) |
| 6. Tools | [`6-Agents/`](6-Agents/) (`00*`, `doc_tools.py`, `weather_tools.py`) | [`6-agents/`](Exercise-Solutions/6-agents/) |
| 7. Agents and the ReAct Loop | [`6-Agents/`](6-Agents/) (`01`-`04`, `06`, `07`) | [`6-agents/`](Exercise-Solutions/6-agents/) |
| 8. Acting Agents and Multi-Agent Systems | [`6-Agents/`](6-Agents/) (`08-notify-agent/`, `09`-`13`) | [`6-agents/`](Exercise-Solutions/6-agents/) |
| 9. Checkpointing | [`7-Checkpointing/`](7-Checkpointing/) | Appendix B |
| 10. Long-Term Memory | [`8-Long-Term-Memory/`](8-Long-Term-Memory/) (`00`-`03`) | Appendix B |
| 11. Memory Types | [`8-Long-Term-Memory/`](8-Long-Term-Memory/) (`04`-`06`, `07-skills/`) | Appendix B |
| 12. Capstone I: A Chatbot That Remembers You | [`9-LTM_chat/`](9-LTM_chat/) | [`12-ltm-chat/`](Exercise-Solutions/12-ltm-chat/) |
| 13. Observability | [`10-observability/`](10-observability/) | Appendix B |
| 14. Evaluation | [`9-Agentic-RAG/`](9-Agentic-RAG/), [`12-Evaluation/`](12-Evaluation/) | [`12-evaluation-agentic-rag/`](Exercise-Solutions/12-evaluation-agentic-rag/) |
| 15. Guardrails | [`11-Guardrails/`](11-Guardrails/) | — |
| 16. Deployment | [`13-Agent-Server/`](13-Agent-Server/) | [`13-agent-server/`](Exercise-Solutions/13-agent-server/) |
| Appendices A, C, D, E | [`Appendix-Code/`](Appendix-Code/) | — |
| Appendix F. PostgreSQL | [`13-Postgres-Setup/`](13-Postgres-Setup/README.md) | — |

The paperback leaves the appendices out; their text is in [`Appendices/`](Appendices/README.md). The eBook includes them.

`util.py` holds `plot_graph`, which saves a picture of any compiled graph; `rag_index.py` builds the small FAISS index some examples search.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'langgraph'` | Activate the virtual environment and run `pip install -r requirements.txt` |
| OpenAI authentication error | Check that `.env` exists in the repository root and holds a valid `OPENAI_API_KEY` |
| Chapter 13 cannot find its LangSmith keys | Copy `10-observability/.env.example` to `10-observability/.env` (see that folder's README) |
| `jupyter: command not found` | The notebooks need Jupyter: `pip install notebook` |
| `KeyError: 'DB_URI'` or a PostgreSQL connection error | Follow [`13-Postgres-Setup/`](13-Postgres-Setup/README.md), then run `python 13-Postgres-Setup/03-verify_connection.py` |
| "file not found" | Run from the repository root, unless the folder's README names another working folder |

## Tested versions and updates

The book was written against the versions pinned in [`requirements.txt`](requirements.txt), including `langgraph==1.2.6`, `langchain==1.3.11`, `langchain-openai==1.3.3` and `langmem==0.0.30`. Install that file and every example runs as printed.

When a library upgrade changes an import or a default, the code here is updated and the change is logged below.

| Date | Library change | What changed in this repo |
|---|---|---|
| 2026-09 | — | Baseline for the first edition. |

# An agentic RAG chatbot

Code for Chapter 14 of *Building AI Agents with LangGraph* (the chatbot that Chapter 14 evaluates; the evaluation code is in [`12-Evaluation/`](../12-Evaluation/)).

**Needs:** `OPENAI_API_KEY`. Copy `.env.example` to `.env` in this folder; add `LANGSMITH_API_KEY` if you want traces.

```text
datasets/         the fictional company's files (CRM exports, projects, revenue, proposal PDFs)
make_datasets.py  rebuilds datasets/
src/              the chatbot: loaders, chunking, vector store, agent, tools, Streamlit app
tests/            unit tests (no model, no network)
```

From the repository root, `pip install -r requirements.txt`. Then, from `9-Agentic-RAG/`:

```bash
python -m src.pipeline      # load datasets/ into Chroma (once)
streamlit run src/app.py    # chat at http://localhost:8501
```

Try "Which sales rep covers Europe?" and "What's the weather in London?".

Unit tests, from the repository root:

```bash
python -m pytest -q 9-Agentic-RAG/tests
```

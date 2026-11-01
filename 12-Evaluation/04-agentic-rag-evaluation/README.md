# Evaluating the agentic RAG chatbot with LangSmith

Code for Chapter 14 of *Building AI Agents with LangGraph*: the chatbot from [`9-Agentic-RAG`](../../9-Agentic-RAG/README.md) with its evaluation added. The application and its evaluation design come from Kerolos Yacoub's practical session ([Evaluation_practical](https://github.com/Kerolos2019/Evaluation_practical)), ported from DeepEval and Langfuse to LangSmith.

**Needs:** `OPENAI_API_KEY` and `LANGSMITH_API_KEY`. Install the dependencies from the repository root (`pip install -r requirements.txt`), then copy `.env.example` to `.env` in this folder and fill in both keys.

```text
src/                      the chatbot (agent, tools, vector store, Streamlit app)
evals/                    golden set, metrics, LangSmith evaluators, run_eval.py and the CI gate
show_example.py           one golden case read back from LangSmith
online_traffic.py         simulated live questions, scored online
review_queue.py           flagged and sampled runs sent to an annotation queue
promote_case.py           a reviewed question added to the golden set
tests/                    unit tests (no model, LangSmith or network)
```

From `12-Evaluation/04-agentic-rag-evaluation/`:

```bash
python -m src.pipeline                    # load the company files into Chroma (once)
python evals/run_eval.py                  # offline evaluation + CI gate
python evals/run_eval.py --set-baseline   # keep a reviewed run as the baseline
python show_example.py
streamlit run src/app.py                  # the chat UI, with online scoring
python online_traffic.py
python review_queue.py
python promote_case.py
```

Unit tests, from the repository root:

```bash
python -m pytest -q 12-Evaluation/04-agentic-rag-evaluation/tests
```

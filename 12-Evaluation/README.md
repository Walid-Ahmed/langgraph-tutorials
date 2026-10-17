# Evaluation

Code for Chapter 14 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY` and `LANGSMITH_API_KEY`, except where noted. Install the dependencies from the repository root with `pip install -r requirements.txt`.

| File | What it shows | Keys |
|---|---|---|
| [`01-minimal-evaluation/minimal_eval.py`](01-minimal-evaluation/minimal_eval.py) | Optional warm-up: two cases, a target, one evaluator, one `evaluate` call. | none |
| [`02-metric-types/rule_and_heuristic.py`](02-metric-types/rule_and_heuristic.py) | Rule-based and heuristic metrics. | none |
| [`02-metric-types/safety.py`](02-metric-types/safety.py) | Safety metrics: toxicity and bias keyword lists. | none |
| [`02-metric-types/rag.py`](02-metric-types/rag.py) | Retrieval metrics: precision, recall, reciprocal rank. | none |
| [`02-metric-types/llm_judge.py`](02-metric-types/llm_judge.py) | An LLM-as-judge metric. | OpenAI |
| [`03-first-langsmith-eval/first_eval.py`](03-first-langsmith-eval/first_eval.py) | A first LangSmith evaluation: five golden cases, one scorer. | OpenAI, LangSmith |
| [`04-agentic-rag-evaluation/`](04-agentic-rag-evaluation/README.md) | The chapter's chatbot evaluated: golden set, nine metrics, a CI gate, online scores, human review. | OpenAI, LangSmith |

Run the scripts in `01`-`03` from the repository root, for example:

```bash
python 12-Evaluation/02-metric-types/rule_and_heuristic.py
```

Unit tests (no model, LangSmith or network), from the repository root:

```bash
pip install -r requirements-dev.txt
python -m pytest -q 12-Evaluation/04-agentic-rag-evaluation/tests
```

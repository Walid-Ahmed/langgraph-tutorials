# Workflow patterns

Code for Chapter 5 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY` in the root `.env`. `03a_parallel_math.py`, `03b_parallel_shared_field.py` and `04a_send_minimal.py` need no key.

| File | What it shows |
|---|---|
| [`00_augmented_llm_structured_output.py`](00_augmented_llm_structured_output.py) | A model call that returns a Pydantic object (structured output). |
| [`01a_prompt_chain_minimal.py`](01a_prompt_chain_minimal.py) | Prompt chaining in four steps. |
| [`01_prompt_chaining.py`](01_prompt_chaining.py) | Prompt chaining: a four-step linear pipeline. |
| [`01_prompt_chaining_quality_gate.py`](01_prompt_chaining_quality_gate.py) | Writes a product description for an online store in a chain of model calls, with a quality gate after the first draft. |
| [`01_prompt_chaining_essay_drafter.py`](01_prompt_chaining_essay_drafter.py) | Prompt chaining: draft, reflect, revise. |
| [`01_rag_retrieve_generate.py`](01_rag_retrieve_generate.py) | RAG as a two-step workflow, retrieve then generate. |
| [`02_routing.py`](02_routing.py) | Routes a student's question to the right tutor. |
| [`02b_routing_feedback.py`](02b_routing_feedback.py) | Classify customer feedback with structured output, then route. |
| [`03a_parallel_math.py`](03a_parallel_math.py) | Three branches in parallel, one node to combine them. |
| [`03b_parallel_shared_field.py`](03b_parallel_shared_field.py) | Three parallel nodes writing one shared field. |
| [`03_parallelization.py`](03_parallelization.py) | Fan-out and fan-in: three independent branches, one aggregator. |
| [`03_parallelization_creative.py`](03_parallelization_creative.py) | Builds a study pack for one topic. |
| [`03_parallelization_translation.py`](03_parallelization_translation.py) | Fan-out into three translations. |
| [`04a_send_minimal.py`](04a_send_minimal.py) | Dynamic fan-out with Send, with no model. |
| [`04b_orchestrator_hr_email.py`](04b_orchestrator_hr_email.py) | Orchestrator-workers on a real task. |
| [`04_orchestrator_workers.py`](04_orchestrator_workers.py) | Orchestrator-workers: a planner model splits the job, Send runs one worker per part. |
| [`04_orchestrator_workers_study_plan.py`](04_orchestrator_workers_study_plan.py) | Turns a learning goal into a weekly study plan. |
| [`05_evaluator_optimizer.py`](05_evaluator_optimizer.py) | Drafts a reply to an upset customer, then has a reviewer check the draft against the company's reply policy. |
| [`05_evaluator_optimizer_max_iterations.py`](05_evaluator_optimizer_max_iterations.py) | The same support-reply loop with a cap on rounds. |

Run any of them from the repository root, for example:

```bash
python "5-Workflows/00_augmented_llm_structured_output.py"
```

`data/employee_handbook.txt` is the fictional handbook the RAG example searches. `diagrams/` holds the graph pictures the scripts save with `util.plot_graph`.

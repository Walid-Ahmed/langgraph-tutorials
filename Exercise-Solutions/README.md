# Exercise Solutions

Runnable solutions to the book's end-of-chapter exercises. Each file is self-contained and runnable from the repo root. Appendix B of the book walks through every solution, including a few short ones that exist only in the book.

Try each exercise before opening its solution.

## Structure

Folder names follow the tutorial numbering, not the book's chapter numbers:

| Folder | Tutorial | Book exercises |
|--------|----------|----------------|
| `1-basics/` | [1. LangGraph Basics](../1-Langgraph%20basics/README.md) | Chapter 2 (and 3.1) |
| `2-reducers/` | [2. Reducers](../2-Reducer/README.md) | Chapter 3 (3.2–3.3) |
| `3-llm-messages/` | [3. LLM Messages](../3_LLM_Messages/README.md) | Chapter 3 (3.4–3.6) |
| `4-conditional-edges/` | [4. Conditional Edges](../4-Conditional%20Edges/README.md) | Chapter 4 |
| `5-workflows/` | [5. Workflows](../5-Workflows/README.md) | Chapter 5 |
| `6-agents/` | [6. Agents](../6-Agents/README.md) | Chapters 6, 7 and 8 |
| `7-checkpointing/` | [7. Checkpointing](../7-Checkpointing/README.md) | Chapter 9 |
| `8-long-term-memory/` | [8. Long-Term Memory](../8-Long-Term-Memory/README.md) | Chapters 10 and 11 |
| `10-observability/` | 10. Observability | Chapter 13 |
| `11-guardrails/` | [11. Guardrails](../11-Guardrails/README.md) | Chapter 15 |
| `12-ltm-chat/` | [9. A Chatbot That Remembers You](../9-LTM_chat/README.md) | Chapter 12 (see its [README](12-ltm-chat/README.md)) |
| `12-evaluation-agentic-rag/` | [12. Evaluation](../12-Evaluation/README.md) | Chapter 14 |
| `13-agent-server/` | [13. Agent Server](../13-Agent-Server/README.md) | Chapter 16 (see its [README](13-agent-server/README.md)) |

## Running a solution

```bash
python "Exercise-Solutions/1-basics/ex1_second_node.py"
```

Solutions that call the OpenAI API require a `.env` file in the repo root:

```bash
OPENAI_API_KEY=your_key_here
```

## Solutions index

### 1. Basics
| File | Exercise |
|------|----------|
| `1-basics/ex1_second_node.py` | 2.1: add `draft` after `classify` to finish Figure 1.4 |
| `1-basics/ex2_visited_nodes.py` | 2.2 / 3.1: track visited nodes in the Celsius graph with a list reducer |
| `1-basics/ex3_input_validation.py` | 2.3: reject temperatures below absolute zero before converting |

### 2. Reducers
| File | Exercise |
|------|----------|
| `2-reducers/ex1_max_reducer.py` | Keep the highest value seen |
| `2-reducers/ex2_deduplicate_list.py` | Append without duplicates |
| `2-reducers/ex3_two_nodes_accumulate.py` | Accumulate count across two nodes |

### 3. LLM Messages
| File | Exercise |
|------|----------|
| `3-llm-messages/ex1_multi_turn.py` | Two-message history, verify recall |
| `3-llm-messages/ex2_system_prompt.py` | Add a system prompt |
| `3-llm-messages/ex3_messages_state.py` | Extend MessagesState with turn_count |

### 4. Conditional Edges
| File | Exercise |
|------|----------|
| `4-conditional-edges/ex1_three_branches.py` | Add a "needs review" branch |
| `4-conditional-edges/ex2_escalate.py` | Listing 4.3's loop, with give-up routed to an escalate node |
| `4-conditional-edges/ex3_llm_grader.py` | Replace keyword scoring with an LLM call |
| `4-conditional-edges/ex5_command_help_desk.py` | A help desk routed with `Command`, no conditional edges (Exercise 4.5) |

### 5. Workflows
| File | Exercise |
|------|----------|
| `5-workflows/ex1_tone_step.py` | Extend prompt chain with a casual tone step |
| `5-workflows/ex2_parallel_fourth_branch.py` | Add a fourth branch (`divide`) to the add/subtract/multiply fan-out (no API key) |
| `5-workflows/ex3_structured_router.py` | Classify input and route to a specialist node |
| `5-workflows/ex3b_router_rag_bonus.py` | 5.4 bonus: a fourth label, `policy`, routed into the RAG chain |
| `5-workflows/ex4_evaluator_loop_guard.py` | Add a MAX_ROUNDS exit to the support-reply review loop |
| `5-workflows/ex5_evaluator_headline_writer.py` | Swap the domain: a news-headline writer graded clear/unclear, with two code checks |
| `5-workflows/ex6_evaluator_strict_score.py` | A numeric 1–10 review score, approve at ≥ 8, plus the round cap |
| `5-workflows/ex7_show_sources.py` | 5.2: record what was retrieved, cite only retrieved chunks (checked in code), and say when the context isn't enough |
| `5-workflows/ex8_review_analyzer.py` | 5.7: split a product review into sentences, then find the longest sentence and count words per sentence in parallel, and merge both into a report (no API key) |

### 6. Agents
| File | Exercise |
|------|----------|
| `6-agents/ex6_1_four_questions.py` | 6.1: four questions to the weather tools, `tool_calls` printed, nothing run |
| `6-agents/ex6_2_temperature_tool.py` | 6.2: add a celsius_to_fahrenheit tool to the weather assistant |
| `6-agents/ex6_3_break_the_schema.py` | 6.3: a bad `units` value, called directly vs through a ToolNode |
| `6-agents/ex6_4_raise_instead_of_return.py` | 6.4: a tool that raises instead of returning stops the run |
| `6-agents/ex6_5_weather_and_picture.py` | 6.5: weather plus a picture in one round (why Chapter 7 needs a loop) |
| `6-agents/ex6_6_add_then_subtract.py` | 6.6: parallel calls on and off for a two-step sum (why dependent steps want `parallel_tool_calls=False`) |
| `6-agents/ex2_iteration_cap.py` | Cap the agent loop at 5 iterations |
| `6-agents/ex3_conversation_memory.py` | Multi-turn agent with carry-over history |
| `6-agents/ex4_give_up_node.py` | 7.2: route the capped case to a node that writes a real reply |
| `6-agents/ex7_3_create_agent.py` | 7.3: `04_rag_as_tool.py`'s agent rebuilt with `create_agent` |
| `6-agents/ex5_reviewer_agent.py` | 8.2: a reviewer agent that can send the report back with a `Command` |
| `6-agents/ex8_7_scripted_supervisor.py` | 8.7: the supervisor with scripted models, showing the feedback path and the `MAX_WORKER_RUNS` cap (no API key) |
| `6-agents/ex8_8_wedding_planner.py` | 8.8: a supervisor plans a wedding with guest-list, venue and budget agents, in an order code enforces |
| `6-agents/ex8_8_break_the_order.py` | 8.8: a scripted supervisor asks for the budget first, with and without the order check (no API key) |

### 7. Checkpointing (book Chapter 9)
| File | Exercise |
|------|----------|
| `7-checkpointing/ex1_sqlite_saver.py` | 9.4: a file-backed checkpointer that survives a restart |

### 8. Long-Term Memory (book Chapters 10 and 11)
| File | Exercise |
|------|----------|
| `8-long-term-memory/ex1_store_by_hand.py` | 10.1: the Store API by hand (no API key) |
| `8-long-term-memory/ex2_approve_procedural.py` | 11.4: approve each procedural-memory change before it is saved |
| `8-long-term-memory/ex3_inspect_before_trust.py` | 11.1: search scores for two timeline facts, and updating a fact by id |

### 10. Observability (book Chapter 13)
| File | Exercise |
|------|----------|
| `10-observability/ex1_time_nodes.py` | 13.1: a timing decorator that finds the slow node (run from `10-observability/`) |

### 11. Guardrails (book Chapter 15)
| File | Exercise |
|------|----------|
| `11-guardrails/ex1_make_them_disagree.py` | 15.1: keyword list vs model judge on five inputs that disagree both ways |
| `11-guardrails/ex2_watch_the_layers.py` | 15.2: Listing 15.9's healthcare assistant on three requests, showing where each layer acted |

### 12. A Chatbot That Remembers You (book Chapter 12)
These import `ltm_chat` from `9-LTM_chat/` (install its `requirements.txt`) and need no API key; see [`12-ltm-chat/README.md`](12-ltm-chat/README.md).

| File | Exercise |
|------|----------|
| `12-ltm-chat/ex1_contradict_yourself.py` | 12.1: contradict a fact, then diff every saved profile version |
| `12-ltm-chat/ex2_two_users.py` | 12.2: two users, two namespaces, no mixing |
| `12-ltm-chat/extra_*.py` | Five extra exercises cut from the printed chapter (break the injection, break the guard, the streaming filter, a profile time limit, conversation summaries) |

### 12. Evaluation (book Chapter 14)
These use LangSmith (`LANGSMITH_API_KEY`, `LANGSMITH_TRACING=true`) and work on copies of the golden dataset, so the chapter's own experiments aren't affected.

| File | Exercise |
|------|----------|
| `12-evaluation-agentic-rag/ex1_new_cases.py` | 14.1: three new cases graded with the chapter's nine evaluators before they join the dataset |
| `12-evaluation-agentic-rag/ex2_judge_agreement.py` | 14.2: hand labels vs gpt-4o and gpt-4o-mini judges on the same 18 answers (`ex2_run1_answers.json`) |
| `12-evaluation-agentic-rag/ex3_substring_safety.py` | 14.3: break the safety checks by matching substrings instead of whole words |
| `12-evaluation-agentic-rag/ex4_performance_rule.txt` | 14.4: the system-prompt rule that worked best for the `rep_performance` case, though not every time (append it to `SYSTEM_PROMPT` in `src/agents.py`) |

### 13. Agent Server (book Chapter 16)
16.1–16.3 need the server in `13-Agent-Server/pending-command-demo/` running; 16.4–16.6 run the FastAPI backend in-process. Use that folder's virtual environment; the commands are in [`13-agent-server/README.md`](13-agent-server/README.md).

| File | Exercise |
|------|----------|
| `13-agent-server/ex1_reuse_thread.py` | 16.1: one thread keeps the cart; a new thread starts empty |
| `13-agent-server/ex2_router_forgets_to_clear.py` | 16.2: drop the clear and watch the command stay in state |
| `13-agent-server/ex3_unknown_command.py` | 16.3: a command the router doesn't know |
| `13-agent-server/ex4_two_users.py` | 16.4: two users, two threads |
| `13-agent-server/ex5_no_checkpointer.py` | 16.5: compile with no checkpointer |
| `13-agent-server/ex6_restart.py` | 16.6: restart the service and read the state back |
| `13-agent-server/ex7_assistant_checkout.py` | 16.7: ask the assistant to pay; it points to the Checkout button |
| `13-agent-server/ex8_no_read_only.py` | 16.8: break the reports agent's read-only lock on purpose |


## Graph Gallery

The diagrams below show the graph shape for each exercise before you open the code.

### 1. Basics

`1-basics/ex1_second_node.py`

```mermaid
flowchart LR
    START([START]) --> CLASSIFY["classify"] --> DRAFT["draft"] --> END([END])
```

`1-basics/ex2_visited_nodes.py`

```mermaid
flowchart LR
    START([START]) --> SCALE["scale"] --> SHIFT["shift"] --> END([END])
```

`1-basics/ex3_input_validation.py`

```mermaid
flowchart TD
    START([START]) --> VALIDATE["validate"]
    VALIDATE --> ROUTE{"above absolute zero?"}
    ROUTE -->|yes| CONVERT["convert"] --> END([END])
    ROUTE -->|no| END
```

### 2. Reducers

`2-reducers/ex1_max_reducer.py`

```mermaid
flowchart LR
    START([START]) --> UPDATE["update"] --> END([END])
```

`2-reducers/ex2_deduplicate_list.py`

```mermaid
flowchart LR
    START([START]) --> UPDATE["update"] --> END([END])
```

`2-reducers/ex3_two_nodes_accumulate.py`

```mermaid
flowchart LR
    START([START]) --> A["node_a"] --> B["node_b"] --> END([END])
```

### 3. LLM Messages

`3-llm-messages/ex1_multi_turn.py`

```mermaid
flowchart LR
    START([START]) --> CHATBOT["chatbot"] --> END([END])
```

`3-llm-messages/ex2_system_prompt.py`

```mermaid
flowchart LR
    START([START]) --> CHATBOT["chatbot"] --> END([END])
```

`3-llm-messages/ex3_messages_state.py`

```mermaid
flowchart LR
    START([START]) --> CHATBOT["chatbot"] --> END([END])
```

### 4. Conditional Edges

`4-conditional-edges/ex1_three_branches.py`

```mermaid
flowchart TD
    START([START]) --> GRADE["grade_node"]
    GRADE --> ROUTE{"score"}
    ROUTE -->|>=70| PASS["pass_node"] --> END([END])
    ROUTE -->|60-69| REVIEW["review_node"] --> END
    ROUTE -->|<60| RETRY["retry_node"] --> END
```

`4-conditional-edges/ex2_escalate.py`

```mermaid
flowchart TD
    START([START]) --> GRADE["grade_node"]
    GRADE --> ROUTE{"pass, retry, or max attempts?"}
    ROUTE -->|pass| PASS["pass_node"] --> END([END])
    ROUTE -->|retry| RETRY["retry_node"] --> GRADE
    ROUTE -->|give_up| ESC["escalate_node"] --> END
```

`4-conditional-edges/ex3_llm_grader.py`

```mermaid
flowchart TD
    START([START]) --> GRADE["grade_node"]
    GRADE --> ROUTE{"score >= 70?"}
    ROUTE -->|yes| PASS["pass_node"] --> END([END])
    ROUTE -->|no| RETRY["retry_node"] --> END
```

`4-conditional-edges/ex5_command_help_desk.py`

```mermaid
flowchart TD
    START([START]) --> TRIAGE["triage"]
    TRIAGE -.->|Command| BILLING["billing"]
    TRIAGE -.->|Command| TECH["tech"]
    BILLING -.->|Command| REFUNDS["refunds"]
    BILLING -.->|Command| END([END])
    REFUNDS --> END
    TECH --> END
```

### 5. Workflows

`5-workflows/ex1_tone_step.py`

```mermaid
flowchart LR
    START([START]) --> DRAFT["generate_draft"] --> CHECK["fact_check"] --> IMPROVE["improve_content"] --> TONE["casual_tone"] --> END([END])
```

`5-workflows/ex2_parallel_fourth_branch.py`

```mermaid
flowchart TD
    START([START]) --> ADD["add"]
    START --> SUB["subtract"]
    START --> MUL["multiply"]
    START --> DIV["divide"]
    ADD --> COMB["combine"]
    SUB --> COMB
    MUL --> COMB
    DIV --> COMB
    COMB --> END([END])
```

`5-workflows/ex3_structured_router.py`

```mermaid
flowchart TD
    START([START]) --> CLASSIFY["classify"]
    CLASSIFY --> ROUTE{"category"}
    ROUTE -->|factual| FACT["factual"] --> END([END])
    ROUTE -->|creative| CREATIVE["creative"] --> END
    ROUTE -->|technical| TECH["technical"] --> END
```

`5-workflows/ex4_evaluator_loop_guard.py`

```mermaid
flowchart TD
    START([START]) --> DRAFT["draft_reply"] --> REVIEW["review_reply"]
    REVIEW --> ROUTE{"approve, revise, or out of rounds?"}
    ROUTE -->|revise| DRAFT
    ROUTE -->|approve| OK["approved"] --> END([END])
    ROUTE -->|out_of_rounds| GAVE["gave_up"] --> END
```

`5-workflows/ex5_evaluator_headline_writer.py`

```mermaid
flowchart TD
    START([START]) --> DRAFT["draft_headline"] --> REVIEW["review_headline"]
    REVIEW --> ROUTE{"clear, or out of rounds?"}
    ROUTE -->|revise| DRAFT
    ROUTE -->|done| END([END])
```

`5-workflows/ex6_evaluator_strict_score.py`

```mermaid
flowchart TD
    START([START]) --> DRAFT["draft_reply"] --> REVIEW["review_reply"]
    REVIEW --> ROUTE{"score >= 8, or out of rounds?"}
    ROUTE -->|revise| DRAFT
    ROUTE -->|approve / out_of_rounds| END([END])
```

`5-workflows/ex8_review_analyzer.py`

```mermaid
flowchart TD
    START([START]) --> SPLIT["split_sentences"]
    SPLIT --> LONG["find_longest"]
    SPLIT --> COUNT["count_words"]
    LONG --> REPORT["write_report"]
    COUNT --> REPORT
    REPORT --> END([END])
```

### 6. Agents

`6-agents/ex6_2_temperature_tool.py` and `6-agents/ex6_5_weather_and_picture.py` (one round of tools)

```mermaid
flowchart TD
    START([START]) --> LLM["llm"]
    LLM --> ROUTER{"tool calls?"}
    ROUTER -->|yes| TOOLS["tools"] --> ANSWER["answer"] --> END([END])
    ROUTER -->|no| END
```

`6-agents/ex2_iteration_cap.py`

```mermaid
flowchart TD
    START([START]) --> LLM["llm"]
    LLM --> ROUTER{"tool calls and under cap?"}
    ROUTER -->|yes| TOOLS["tools"] --> LLM
    ROUTER -->|no| END([END])
```

`6-agents/ex3_conversation_memory.py`

```mermaid
flowchart TD
    START([START]) --> LLM["llm"]
    LLM --> ROUTER{"tool calls?"}
    ROUTER -->|yes| TOOLS["tools"] --> LLM
    ROUTER -->|no| END([END])
```

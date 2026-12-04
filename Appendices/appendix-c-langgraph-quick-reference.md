# Appendix C — LangGraph Quick Reference


You've met a lot of names in this book: reducers and routers, checkpointers and Stores, `Send` and `Command`, `interrupt()` and `create_agent`. Each one was explained where it first mattered, in the middle of an example. That's the right place to learn a name and the wrong place to look one up six months later. This appendix is the place to look it up.

It has four parts. §C.1 is one short program that uses the core of the API, so you can see the pieces working together again in a minute. §C.2 is the cheat-sheet: what you write, what it does, and the section that teaches it. §C.3 is a glossary of the book's terms in plain words, and §C.4 lists the versions everything was tested with, followed by where to read further.

---

## C.1 The core API in one program

If you've been away from LangGraph for a while, this listing is the fastest way back. It packs items for a trip one at a time in a loop, then pauses to ask a person whether to go. In about fifty lines it uses a reducer, a partial update, a router with a mapping, a checkpointer, a `thread_id`, `interrupt()` and `Command(resume=...)`: most of what Chapters 2 to 9 built.

**Listing C.1** — *The core LangGraph API in one small program. (Repo: `Appendix-Code/C-quick-reference/one_page_refresher.py`.)*
```python
# one_page_refresher.py: the book's core LangGraph API in one small program (Appendix C, Listing C.1).
# A packing helper: a loop packs items one at a time, then the graph pauses
# for a person's OK before it finishes. Uses a reducer, a conditional edge with
# a mapping, a checkpointer, a thread_id, interrupt() and Command(resume=...).
# No API key needed. Run from the repository root:
#   python "Appendix-Code/C-quick-reference/one_page_refresher.py"

import operator
from typing import Annotated

from typing_extensions import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

ITEMS_TO_PACK = ["passport", "charger", "umbrella"]


class TripState(TypedDict):
    packed: Annotated[list[str], operator.add]  # reducer: new items are appended
    approved: bool                             # no reducer: a new value replaces the old


def pack_next(state: TripState) -> dict:
    next_item = ITEMS_TO_PACK[len(state["packed"])]
    return {"packed": [next_item]}  # a partial update: only this field changes


def route_after_packing(state: TripState) -> str:
    # A router returns a label; the mapping below turns the label into a node name.
    return "more" if len(state["packed"]) < len(ITEMS_TO_PACK) else "done"


def ask_person(state: TripState) -> dict:
    # interrupt() pauses the run here and hands the question to the caller.
    # The value passed to Command(resume=...) at the bottom becomes `answer`.
    answer = interrupt(f"Packed {state['packed']}. Ready to go?")
    return {"approved": answer == "yes"}


builder = StateGraph(TripState)
builder.add_node("pack_next", pack_next)
builder.add_node("ask_person", ask_person)
builder.add_edge(START, "pack_next")
mapping = {"more": "pack_next", "done": "ask_person"}  # label -> next node
builder.add_conditional_edges("pack_next", route_after_packing, mapping)
builder.add_edge("ask_person", END)
graph = builder.compile(checkpointer=InMemorySaver())  # interrupt() needs a checkpointer

config = {"configurable": {"thread_id": "trip-1"}}  # which saved conversation to use
initial_state = {"packed": [], "approved": False}

result = graph.invoke(initial_state, config)
print("Paused with:", result["__interrupt__"][0].value)

snapshot = graph.get_state(config)  # the saved checkpoint for this thread
print("Waiting at:", snapshot.next)

# The hard-coded "yes" stands in for a person clicking Approve in a real app.
result = graph.invoke(Command(resume="yes"), config)
print("Final state:", result)
```

```bash
python "Appendix-Code/C-quick-reference/one_page_refresher.py"
```

**Output**
```text
Paused with: Packed ['passport', 'charger', 'umbrella']. Ready to go?
Waiting at: ('ask_person',)
Final state: {'packed': ['passport', 'charger', 'umbrella'], 'approved': True}
```

Read it top to bottom and each line maps to a chapter. `TripState` has one field with a reducer (`packed`, where `operator.add` appends new items) and one without (`approved`, where a new value replaces the old), which is Chapter 3's distinction. `pack_next` returns only the field it changes, Chapter 2's partial update. `route_after_packing` returns a label and `mapping` turns it into a node name, the router-and-mapping pair from Chapter 4, and the `"more"` label points back at `pack_next`, which makes it a loop. `ask_person` calls `interrupt()`, so the first `invoke` stops there and returns the question under the `__interrupt__` key. That only works because the graph was compiled with a checkpointer and called with a `thread_id`, which is Chapter 9. The second `invoke` passes `Command(resume="yes")`, and the `"yes"` becomes the return value of `interrupt()` inside `ask_person`. The hard-coded `"yes"` stands in for a person's click.

---

## C.2 Cheat-sheet

Each table covers one area of the API. The **Section** column points to where the book teaches it, with the full explanation and a runnable listing.

### Defining state

| What you write | What it does | Section |
|---|---|---|
| `class State(TypedDict): field: type` | Declares the state's fields and their types. Every node reads this dict | §2.2 |
| `field: Annotated[list[str], operator.add]` | Attaches a **reducer**: a node's update is appended instead of replacing the old value | §3.2 |
| `messages: Annotated[list[AnyMessage], add_messages]` | The chat-history reducer: appends new messages, replaces one that has the same `id` | §3.5 |
| `class State(MessagesState): ...` | A ready-made state with a `messages` field and `add_messages`; add your own fields below it | §3.7 |
| `class State(BaseModel): ...` | A Pydantic model as the state: nodes read `state.field`, and the input is validated | §2.2, Appendix D |
| `return {"field": value}` | A **partial update**: a node returns only the fields it changes | §2.3 |

### Building and running a graph

| What you write | What it does | Section |
|---|---|---|
| `builder = StateGraph(State)` | Starts a graph whose nodes share `State` | §2.3 |
| `builder.add_node("name", function)` | Adds a node. The string is the node's name in edges; the function is what runs | §2.3 |
| `builder.add_edge(START, "a")`, `add_edge("a", END)` | Fixed edges. `START` and `END` are constants imported from `langgraph.graph` | §2.3 |
| `graph = builder.compile()` | Checks the wiring and returns a runnable graph | §2.3 |
| `result = graph.invoke(initial_state)` | Runs to the end and returns the final state as a dict | §2.3 |
| `for update in graph.stream(initial_state, stream_mode="updates")` | Yields `{node_name: what_it_returned}` after each node | §5.4 |
| `stream_mode="values"` | Yields the whole state after each step | §16.5 |
| `stream_mode="messages"` | Yields model output token by token, for a chat window | §12.8 |
| `await graph.ainvoke(...)`, `graph.astream(...)` | Async versions, for servers such as FastAPI | §16.9, Appendix E |
| `graph.get_graph().draw_mermaid_png()` | Draws the graph as a PNG; `plot_graph(graph)` in `util.py` saves it | §2.5 |

### Branches, loops and fan-out

| What you write | What it does | Section |
|---|---|---|
| `builder.add_conditional_edges("a", router, mapping)` | After `a`, calls `router(state)`; its label picks the next node through `mapping` | §4.1–4.2 |
| A mapping entry that points to an earlier node | A loop. Give it an exit, such as a counter or a score | §4.4 |
| `graph.invoke(state, {"recursion_limit": 50})` | Caps the number of steps; past it, `GraphRecursionError` is raised. The default is 10,007, so set a small one on any loop | §4.4 |
| Two edges out of one node | Both targets run in the same step (parallel). Fields both write need a reducer, or you get `InvalidUpdateError` | §5.4 |
| `return [Send("worker", {"piece": p}) for p in pieces]` | From a router: starts one `worker` run per item, each with its own input | §5.5 |
| `return Command(goto="next", update={...})` | From a node: updates state *and* picks the next node in one return | §7.4, §8.2 |
| `builder.add_node("team", subgraph)` | A compiled graph used as a node of a bigger one | §8.3 |
| `add_node(..., retry_policy=RetryPolicy(max_attempts=3))` | Re-runs a node that raised, for flaky network calls | §6.7 |

### Models and messages

| What you write | What it does | Section |
|---|---|---|
| `HumanMessage`, `AIMessage`, `SystemMessage`, `ToolMessage` | The four message types: the user, the model, the system prompt, a tool's result | §3.4 |
| `llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)` | A chat model. Reads `OPENAI_API_KEY` from the environment | §3.6 |
| `init_chat_model("openai:gpt-4o-mini")` | The same, with the provider named in a string | §8.4 |
| `llm.invoke(messages)` | Sends the whole list, returns one `AIMessage` | §3.6 |
| `llm.with_structured_output(MyModel)` | The reply comes back as a checked `MyModel` object, not text | §5.3, Appendix D |

### Tools and agents

| What you write | What it does | Section |
|---|---|---|
| `@tool` on a function with a docstring and type hints | Makes a tool. The docstring and hints become the description the model reads | §6.2 |
| `llm.bind_tools(tools)` | Lets the model *propose* calls. It never runs them | §6.1 |
| `ToolNode(tools)` | A node that runs the proposed calls and returns `ToolMessage`s | §6.5 |
| `tools_condition` | A ready-made router: to `"tools"` if the last message has tool calls, else to `END` | §6.5 |
| `@tool(response_format="content_and_artifact")` | Returns text for the model plus data for your code | §6.8 |
| `create_agent(model, tools, system_prompt=...)` | The whole agent loop, prebuilt | §7.4 |
| `create_agent(..., middleware=[...])` | Hooks that run before and after model and tool calls | §7.6, §15.3 |
| `ToolCallLimitMiddleware`, `ModelCallLimitMiddleware` | Stop an agent after a number of calls | §7.6 |
| `PIIMiddleware` | Finds and masks personal data on the way in or out | §15.4 |

### Checkpoints and people in the loop

| What you write | What it does | Section |
|---|---|---|
| `builder.compile(checkpointer=InMemorySaver())` | Saves a checkpoint between every two steps, in memory. `MemorySaver` is the same class under an older name | §9.2 |
| `config = {"configurable": {"thread_id": "t1"}}` | Names the conversation. Same id, same saved state | §9.2, §9.5 |
| `graph.get_state(config)` | The latest checkpoint: `.values` (a dict), `.next` (a tuple of node names) | §9.4 |
| `graph.get_state_history(config)` | Every checkpoint of the thread, newest first | §9.6 |
| `graph.update_state(config, {...})` | Writes into the saved state, as if a node had returned it | §9.8, Appendix G |
| `answer = interrupt("question")` | Pauses inside a node; the caller sees the question under `__interrupt__` | §9.8 |
| `graph.invoke(Command(resume=value), config)` | Continues a paused run; `value` becomes what `interrupt()` returns | §9.8 |
| `compile(..., interrupt_before=["node"])` | Pauses before a node without changing its code. Continue with `invoke(None, config)` | §9.8 |
| `SqliteSaver`, `PostgresSaver`, `AsyncPostgresSaver` | Checkpointers that survive a restart. Same API | §9.9, Appendix F |

### Long-term memory

| What you write | What it does | Section |
|---|---|---|
| `store = InMemoryStore()` | A place for facts that outlive one thread | §10.2 |
| `store.put(namespace, key, value)` | Saves a dict under a namespace (a tuple such as `("users", "amira")`) and a key | §10.2 |
| `store.get(namespace, key)` | Reads one item back; `.value` is the dict | §10.2 |
| `store.search(namespace, query=...)` | Finds items, by meaning when the Store has an embedding index | §10.2, §11.3 |
| `builder.compile(store=store)` | Gives the graph's nodes the Store | §10.3 |
| `def node(state, runtime: Runtime[Context])` | The node receives `runtime.store` and `runtime.context` (who is asking) | §10.3 |
| `graph.invoke(..., context=Context(user_id="amira"))` | Passes the run's context, such as the user | §10.3 |
| `PostgresStore` | A Store that survives a restart | §10.5, Appendix F |

### Seeing and serving a graph

| What you write | What it does | Section |
|---|---|---|
| `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` | Turns on tracing for every graph and model call, with no code change | §13.3 |
| `@traceable` | Traces a plain Python function too | §13.6 |
| `langgraph.json` + `langgraph dev` | Serves your graph as an API with threads, runs and a debugging UI | §16.1–16.2 |
| `get_sync_client(url=...)` | Calls a served graph from Python | §16.5 |
| FastAPI + `AsyncPostgresSaver` in a lifespan | Your own backend in front of the graph | §16.9, Appendix E |

---

## C.3 Glossary

These are the book's terms, in plain words. A term in **bold** inside a definition has its own entry.

**Agent.** A graph in which a model decides which tool to call next, how many times, and when to stop. Compare **workflow**. (Chapter 7)

**Checkpoint.** A saved copy of the state's values and the graph's position, taken between two steps. (Chapter 9)

**Checkpointer.** The object that saves and loads **checkpoints**: `InMemorySaver`, `SqliteSaver`, `PostgresSaver`. You give it to `compile()`. (Chapter 9)

**Command.** A value a node can return to update state and choose the next node at once (`goto`), or a value you pass to `invoke` to continue a paused run (`resume`). (Chapters 7, 9)

**Conditional edge.** An edge whose target is chosen at run time by a **router**. (Chapter 4)

**Context (runtime context).** Facts about a run that aren't part of the conversation, such as the user's id, passed with `context=` and read from `runtime.context`. (Chapter 10)

**Edge.** A connection that says which node runs next. (Chapter 2)

**Episodic memory.** Memory of past examples, such as approved answers, used to guide new ones. (Chapter 11)

**Graph.** Nodes and edges around a shared **state**. `StateGraph` builds it; `compile()` makes it runnable. (Chapter 2)

**Guardrail.** A check that runs before, during or after the model, and can block, change or flag what passes. (Chapter 15)

**Handoff.** One agent passing the work, and the control, to another. (Chapter 8)

**Interrupt.** A pause inside a node, made with `interrupt()`, that waits for a person's answer. Needs a **checkpointer**. (Chapter 9)

**Long-term memory.** What the agent knows about a user across all their **threads**, kept in a **Store**. (Chapter 10)

**Mapping.** The dict in `add_conditional_edges` that turns a router's label into a node name. (Chapter 4)

**Middleware.** Code attached to `create_agent` that runs at fixed points around model and tool calls. (Chapters 7, 15)

**Namespace.** The tuple that groups items in a **Store**, such as `("users", "amira")`, like a folder path. (Chapter 10)

**Node.** A Python function that reads the state and returns a **partial update**. (Chapter 2)

**Partial update.** The dict a node returns: only the fields it changes. (Chapter 2)

**Procedural memory.** Instructions the agent follows, which it, or a person, can rewrite over time. (Chapter 11)

**Reducer.** The rule that merges a node's update into a field, such as `operator.add` or `add_messages`. Without one, the new value replaces the old. (Chapter 3)

**Router.** A function that reads the state and returns a label for a **conditional edge**. It doesn't change state. (Chapter 4)

**Semantic memory.** Facts about the user or the world, such as "Amira prefers window seats". (Chapter 11)

**`Send`.** An object a router returns to start a node once per item, each with its own input. (Chapter 5)

**State.** The shared dict every node reads and updates, declared with a `TypedDict`, `MessagesState` or a Pydantic model. (Chapter 2)

**Store.** The key-value database for **long-term memory**, organized by **namespace** and key. (Chapter 10)

**Structured output.** A model reply that fills in a Pydantic form instead of writing free text. (Chapter 5, Appendix D)

**Subgraph.** A compiled graph used as a node inside another graph. (Chapter 8)

**Super-step.** One round of the graph in which every node scheduled for that round runs, in parallel; their updates are merged before the next round. (Chapters 4 and 5)

**Thread.** One saved conversation, named by its `thread_id`. Its **checkpoints** belong to it alone. (Chapter 9)

**Tool.** A function the model can ask to call, described by its name, docstring and arguments. (Chapter 6)

**Trace.** The record of one run, with every node, model call and tool call in it, as LangSmith shows it. (Chapter 13)

**Workflow.** A graph whose path your edges decide, so the number and order of steps is known in advance. Compare **agent**. (Chapter 5)

---

## C.4 Versions and further reading

Every listing was run against these versions. They are pinned in the companion repository's `requirements.txt`, and Appendix A explains how to install them.

| Library | Version | Notes |
|---|---|---|
| Python | 3.10 or newer | Runs in the book used 3.13 |
| langgraph | 1.2.6 | Chapter 16's project pins 1.2.16 in its own `pyproject.toml` |
| langchain | 1.3.11 | |
| langchain-openai | 1.3.3 | |
| langchain-community | 0.4.2 | |
| langgraph-checkpoint-postgres | 3.1.0 | Chapter 16's project: 3.2.0 |
| langmem | 0.0.30 | Chapter 11 |
| langsmith | 0.16.6 | Chapters 13 and 14 |
| pydantic | 2.13.4 | |
| fastapi | 0.162.0 | Chapter 16 and Appendix E |
| uvicorn | 0.54.0 | Chapter 16 and Appendix E |
| openai | 2.44.0 | The OpenAI client under `langchain-openai` |

LangGraph changes quickly. When a name in this appendix doesn't match a newer release, the official documentation is the place to check, and the companion repository is kept up to date with it. These are the pages we found most useful:

- **LangGraph documentation**, docs.langchain.com/oss/python/langgraph/overview. Start with the *Graph API* page for state, nodes, edges and reducers, *Persistence* for checkpointers and the Store, *Interrupts* for people in the loop, and *Streaming* for the stream modes.
- **LangChain documentation**, docs.langchain.com. Models, messages, tools, `create_agent` and middleware.
- **LangSmith documentation**, docs.langchain.com/langsmith. Tracing (Chapter 13) and evaluation (Chapter 14).
- **"Building effective agents"**, Anthropic, anthropic.com/engineering/building-effective-agents. The workflow patterns of Chapter 5 and the case for the simplest shape that works.
- **Pydantic documentation**, docs.pydantic.dev, and **FastAPI documentation**, fastapi.tiangolo.com. The references behind Appendices D and E.

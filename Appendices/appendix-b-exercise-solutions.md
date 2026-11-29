# Appendix B — Exercise Solutions

> **In this appendix**
> - Worked solutions for the exercises in Chapters 1–14 and 16
> - For each one: the approach, the code that changes (not the whole file again), the output to expect, and *why* it works
> - A pointer to the full runnable file in the companion repository's `Exercise-Solutions/` folder where one exists

**Try first, then read.** Every exercise is designed so that the gap between "I read the chapter" and "I can build it" is exactly what you practice. When you do open a solution, compare its *approach* with yours instead of just checking that it runs: most exercises have more than one valid wiring, and a different wiring that works is a correct answer.

Three conventions keep this appendix short:

- **Only the changes are shown.** Each solution starts from the chapter's listing and shows the new or changed lines. The full runnable file is named in the caption when the companion repository has one.
- **LLM output varies.** Where a solution calls a model, the output shown is representative; what should match is the *structure*: which nodes ran, which tools were called, what is in state. Solutions with no model call show exact output.
- **Sections are numbered by chapter** — B.2 is Chapter 2, B.13 is Chapter 13, so you can jump straight from an exercise to its solution. (Chapter 1's exercises need no code; Chapters 15 and 17 carry their own project work.)
- **Setup is assumed.** Every solution runs from the repository root with the `.env` from Appendix A.

> **A note on folder names.** The repository's solution folders follow the tutorial numbering, not the book's chapter numbers: `Exercise-Solutions/1-basics/` holds Chapter 2's solutions, `2-reducers/` and `3-llm-messages/` both hold Chapter 3's, and so on. Each section below names its folder. Solutions marked *(book-only)* are given here in full and are not yet files in the repository.

---

## B.1 Chapter 1 — Why LangGraph?

*No repository folder: these three are pencil-and-paper exercises.*

### Exercise 1.1 — Draw your own job

There's no single right drawing, so check yours against the four marks. A **decision** is any box with more than one arrow leaving it. A **loop** is any arrow that points back to an earlier box. A **tool call** is any step that needs something outside the model, such as a calendar, a database, or a search. **Memory** is anything written in one run and read in a later one.

Most real jobs show at least a decision and a tool call. If yours has none of the four, it's a straight line, and §1.4's advice applies: write a function. If it has all four, you've drawn a full agent, and every chapter from here adds one of those marks to your toolbox.

### Exercise 1.2 — Workflow or agent?

| Task | Build | Who decides the next step |
|---|---|---|
| (a) Translate, then check the length | a workflow (a chain) | you: two fixed steps, in order |
| (b) Sort feedback into three queues | a workflow (routing) | you wired three branches; the model only picks a label |
| (c) Flight and hotel under $500 | an agent | the model: how many searches it needs depends on what the first ones return |

The test is the hint's: for (a) and (b) you can list every path before the request arrives, so you wire them. For (c) you can't, because the second search depends on the first result. Chapter 5 builds (a) and (b); Chapter 7 builds the loop that (c) needs.

### Exercise 1.3 — Apply the node contract by hand

After the merge the state is `{"email": "Lunch Tue?", "kind": "meeting", "reply": "Sure, Tue!"}`. The node returned one key, so one field was added and the other two passed through untouched.

The second node breaks the contract twice. It **mutates** the incoming state, which a node should treat as read-only, and it **returns the whole state**, so it claims to have written `email` and `kind` when it only wrote `reply`. With one node that goes unnoticed. With two nodes running in the same step (Chapter 5), both would "write" every field, and the run fails or one node's real update is lost. Return only what you changed.

---

## B.2 Chapter 2 — Your First Graph

*Repository folder: `Exercise-Solutions/1-basics/`.*

### Exercise 2.1 — Finish Figure 1.4

One new field and one new node, and `END` moves one step further along, exactly as in Listing 2.2.

**Listing B.1** — *A `draft` node after `classify`. (Repo: `Exercise-Solutions/1-basics/ex1_second_node.py`.)*
```python
class State(TypedDict):
    email: str
    kind: str       # written by classify, read by draft
    reply: str      # new field: written by draft


def draft(state: State) -> dict:
    if state["kind"] == "meeting":
        return {"reply": "Sure, Tue!"}
    return {"reply": "Thanks, noted."}


graph.add_node("classify", classify)
graph.add_node("draft", draft)
graph.add_edge(START, "classify")
graph.add_edge("classify", "draft")     # was: classify -> END
graph.add_edge("draft", END)
```

**Output:**
```text
{'email': 'Lunch Tue?', 'kind': 'meeting', 'reply': 'Sure, Tue!'}
```

`draft` reads `kind`, the field `classify` just wrote, and returns a *partial* update. It never touches `email` or `kind`, so both ride along unchanged in the state. That's Figure 1.4, running.

### Exercise 2.2 — Track the nodes visited

The surprise is the point. With `visited: list` and no reducer, each node's return *replaces* the list:

```python
def scale(state):  return {"scaled": state["celsius"] * 9 / 5, "visited": ["scale"]}
def shift(state):  return {"fahrenheit": state["scaled"] + 32, "visited": ["shift"]}
```

**Output:**
```text
{'celsius': 25, 'scaled': 45.0, 'fahrenheit': 77.0, 'visited': ['shift']}
```

With only Chapter 2's tools, the workaround is to read the old list and return a new, longer one:

```python
def shift(state):
    return {"fahrenheit": state["scaled"] + 32,
            "visited": state["visited"] + ["shift"]}      # copy the old list forward
```

That works (`['scale', 'shift']`), but it is awkward for two reasons. Every node has to remember to do it, and one node that forgets silently wipes the history. And if two nodes ever run *in the same step* (Chapter 5's fan-out), both copy the same old list and one write is lost. The fix is to move the "how to combine" rule out of the nodes and into the state schema, which is exactly what a reducer does (Exercise 3.1).

### Exercise 2.3 — Validate the input

The node writes the verdict; a router reads it and names the next node.

**Listing B.2** — *Validate, then branch. (Repo: `Exercise-Solutions/1-basics/ex3_input_validation.py`.)*
```python
class TempState(TypedDict):
    celsius: float
    fahrenheit: float
    error: str          # new field: written only by validate


def validate(state: TempState) -> dict:
    if state["celsius"] < -273.15:
        return {"error": "below absolute zero"}
    return {}                                   # nothing to change


def route_after_validate(state: TempState) -> str:
    return "error" if "error" in state else "ok"


graph.add_node("validate", validate)
graph.add_node("convert", convert)
graph.add_edge(START, "validate")
mapping = {"ok": "convert", "error": END}      # key from the router -> next node
graph.add_conditional_edges("validate", route_after_validate, mapping)
graph.add_edge("convert", END)
```

**Output:**
```text
celsius=25   -> {'celsius': 25, 'fahrenheit': 77.0}
celsius=-300 -> {'celsius': -300, 'error': 'below absolute zero'}
```

Notice that `validate` returns `{}` on the happy path. An empty dict is a perfectly valid partial update: "I looked, and nothing needs to change." The router can test `"error" in state` because a field nobody has written yet isn't in the state at all.

---

## B.3 Chapter 3 — State That Grows: Reducers and Chat History

*Repository folders: `Exercise-Solutions/2-reducers/` (Exercises 3.1–3.3) and `Exercise-Solutions/3-llm-messages/` (Exercises 3.4–3.6).*

### Exercise 3.1 — Finish Exercise 2.2 properly

**Listing B.3** — *`operator.add` as the reducer. (Repo: `Exercise-Solutions/1-basics/ex2_visited_nodes.py`.)*
```python
from operator import add
from typing import Annotated


class TempState(TypedDict):
    celsius: float
    scaled: float
    fahrenheit: float
    visited: Annotated[list, add]     # combine old + new by concatenation


def scale(state: TempState) -> dict:
    return {"scaled": state["celsius"] * 9 / 5, "visited": ["scale"]}


def shift(state: TempState) -> dict:
    return {"fahrenheit": state["scaled"] + 32, "visited": ["shift"]}
```

**Output:**
```text
visited = ['scale', 'shift']
```

Each node now returns only *its own* contribution, a one-element list. LangGraph calls `add(old, new)` (`['scale'] + ['shift']`) for you. The nodes no longer need to know the list's history, which is exactly the property that makes parallel branches safe.

### Exercise 3.2 — A "keep the maximum" reducer

A reducer is any function `(current, new) -> combined`.

**Listing B.4** — *A custom reducer. (Repo: `Exercise-Solutions/2-reducers/ex1_max_reducer.py`.)*
```python
def keep_max(current: int, new: int) -> int:
    return max(current, new)


class ScoreState(TypedDict):
    high_score: Annotated[int, keep_max]


def round_one(state): return {"high_score": 72}
def round_two(state): return {"high_score": 45}      # lower — must NOT win
```

**Output:**
```text
{'high_score': 72}
```

Swap the order of the two nodes and the result is still 72: the reducer, not the write order, decides. That is the lesson: "add" is only one combining rule among many. Others you will meet: `add_messages` (append, but replace a message with the same id), "keep the latest non-empty", and set union.

### Exercise 3.3 — Break it on purpose, then fix it

*(book-only)* Without a reducer, a node's single-message return clobbers the history:

```python
class BrokenChat(TypedDict):
    messages: list                                  # no reducer


def reply(state):
    return {"messages": [AIMessage("Nice to meet you!")]}

initial_state = {"messages": [HumanMessage("Hi"), HumanMessage("I'm Alex")]}
result = graph.invoke(initial_state)
print(len(result["messages"]))
```

**Output:**
```text
1
```

The fix is one annotation:

```python
from langgraph.graph.message import add_messages

class FixedChat(TypedDict):
    messages: Annotated[list, add_messages]
```

**Output:**
```text
3
```

Why `add_messages` and not `operator.add`? Both append. `add_messages` also accepts plain dicts and converts them to message objects, assigns ids, and *replaces* a message when a new one arrives with the same id, which is how later chapters edit or remove messages in place.

### Exercise 3.4 — Prove the history is really sent

**Listing B.5** — *Two human turns in one invoke. (Repo: `Exercise-Solutions/3-llm-messages/ex1_multi_turn.py`.)*
```python
initial_state = {
    "messages": [
        HumanMessage(content="My name is Alex."),
        HumanMessage(content="What is my name?"),
    ]
}

final_state = app.invoke(initial_state)

print("Full conversation:")
for msg in final_state["messages"]:
    print(f"  {msg.__class__.__name__}: {msg.content}")
```

**Output** (representative):
```text
Full conversation:
  HumanMessage: My name is Alex.
  HumanMessage: What is my name?
  AIMessage: Your name is Alex.
```

Delete the first message and re-run: the model now says it does not know your name. Nothing about the model changed: only what you sent. That is the second half of Chapter 3 in two runs: **a chat model remembers exactly what is in the list you pass it, and nothing else.**

### Exercise 3.5 — Add a system prompt

**Listing B.6** — *A system message rides in the same list. (Repo: `Exercise-Solutions/3-llm-messages/ex2_system_prompt.py`.)*
```python
initial_state = {
    "messages": [
        SystemMessage(content="You are a helpful assistant who always answers in exactly one sentence."),
        HumanMessage(content="Explain what a vector database is."),
    ]
}

final_state = app.invoke(initial_state)
print(final_state["messages"][-1].content)
```

**Output** (representative):
```text
A vector database stores data as numerical embeddings so it can quickly find items that are semantically similar to a query.
```

Placement matters: put the `SystemMessage` first. Most chat models treat a system message as standing instructions for everything after it.

### Exercise 3.6 — Extend `MessagesState`

**Listing B.7** — *Messages plus a counter. (Repo: `Exercise-Solutions/3-llm-messages/ex3_messages_state.py`.)*
```python
from operator import add
from langgraph.graph import MessagesState


class ChatState(MessagesState):          # inherits messages + add_messages
    turn_count: Annotated[int, add]


def chat(state: ChatState) -> dict:
    response = llm.invoke(state["messages"])
    return {"messages": [response], "turn_count": 1}     # "+1", merged by the reducer


initial_state = {"messages": [HumanMessage("Hello!")], "turn_count": 0}
result = app.invoke(initial_state)
print(len(result["messages"]), result["turn_count"])
```

**Output:**
```text
2 1
```

Two keys, two reducers: `messages` appends, `turn_count` adds. Without the `add` annotation you would instead write `{"turn_count": state["turn_count"] + 1}`, also correct, and simpler for a single-node graph.

---

## B.4 Chapter 4 — Conditional Edges

*Repository folder: `Exercise-Solutions/4-conditional-edges/`.*

### Exercise 4.1 — A third branch

**Listing B.8** — *Three outcomes from one router. (Repo, excerpt: `Exercise-Solutions/4-conditional-edges/ex1_three_branches.py`.)*
```python
def grade_node(state: AgentState) -> dict:
    text = state["answer"].lower()
    if "rag" in text:
        score = 90
    elif "retrieval" in text and "generation" not in text:
        score = 65                                   # borderline
    else:
        score = 50
    return {"score": score}


def review_node(state: AgentState) -> dict:
    return {"result": "Needs human review 👀"}


def route_after_grade(state: AgentState) -> Literal["pass_node", "review_node", "retry_node"]:
    if state["score"] >= 70:
        return "pass_node"
    elif state["score"] >= 60:
        return "review_node"
    return "retry_node"


graph.add_node("review_node", review_node)
graph.add_conditional_edges("grade_node", route_after_grade)
graph.add_edge("review_node", END)                  # the new branch needs an exit too
```

**Output:**
```text
'RAG combines retrieval and generation' -> 90 -> Passed ✅
'It uses retrieval'                     -> 65 -> Needs human review 👀
'It is a database'                      -> 50 -> Retry needed 🔁
```

Three edits, and each is in a different place: the evidence (node), the decision (router), and the topology (the router's `Literal` plus an exit edge). That separation is why the change was easy.

### Exercise 4.2 — Hand off instead of giving up

**Listing B.9** — *The give-up exit goes to a node that says what happened. (Repo, excerpt: `Exercise-Solutions/4-conditional-edges/ex2_escalate.py`.)*
```python
def escalate_node(state: ReplyState) -> dict:      # NEW: the hand-off
    return {"result": f"Needs a human (score {state['score']} "
                      f"after {state['attempts']} attempts)"}


graph.add_node("escalate_node", escalate_node)      # NEW

mapping = {"pass": "pass_node", "retry": "retry_node",
           "give_up": "escalate_node"}              # CHANGED: was END
graph.add_conditional_edges("grade_node", route_after_grade, mapping)
graph.add_edge("escalate_node", END)                # NEW
```

**Output** (a real run, for the reply that never passes; the model's wording will differ):
```text
  attempt 1: score 0
    Thanks for contacting us about your refund.
  attempt 2: score 33
    Sorry, and thanks for contacting us about your refund.
  attempt 3: score 67
    Sorry, and thanks for contacting us about your refund. Please allow 5 business days for processing.
Final State: {'draft': 'Sorry, and thanks for contacting us about your refund. Please allow 5 business days for processing.', 'score': 67, 'attempts': 3, 'result': 'Needs a human (score 67 after 3 attempts)'}
```

The router didn't change at all: it still returns the key `"give_up"`. Only the mapping decides what that key means, which is the payoff of keys from §4.2. The run now ends with a result a caller can act on, instead of a stale `"Retry needed"` that looks like the loop is still going.

### Exercise 4.3 — A real LLM grader

**Listing B.10** — *The model writes the evidence; the router still just reads it. (Repo: `Exercise-Solutions/4-conditional-edges/ex3_llm_grader.py`.)*
```python
llm = ChatOpenAI(model="gpt-4o", temperature=0)


def grade_node(state: AgentState) -> dict:
    reply = llm.invoke(
        "Score this answer to 'What is RAG?' from 0-100. "
        f"Respond with only the number.\n\nAnswer: {state['answer']}"
    ).content
    try:
        score = int(reply.strip())
    except ValueError:
        score = 0                                   # unparseable => fail safe
    return {"score": score}
```

The router is unchanged, which is the design win. Two things should now make you uneasy, and both point at Chapter 5. First, "respond with only the number" is a *request*; a model that answers "Score: 85" breaks `int()`. Second, the score is a bare number with no reason attached. `llm.with_structured_output(Grade)` with a Pydantic model containing `score: int = Field(ge=0, le=100)` and `reason: str` fixes both: the reliable-classification pattern from §5.4 and Appendix D.

---

## B.5 Chapter 5 — Workflow Patterns

*Repository folder: `Exercise-Solutions/5-workflows/`.*

### Exercise 5.1 — Extend a chain

**Listing B.11** — *One more stage, one more field. (Repo: `Exercise-Solutions/5-workflows/ex1_tone_step.py`.)*
```python
class State(TypedDict):
    topic: str
    content: str
    improved_content: str
    casual_version: str                  # new field, written by exactly one node


def make_casual(state: State) -> dict:
    msg = llm.invoke("Rewrite this in a relaxed, casual tone, keeping every fact:\n\n"
                     f"{state['improved_content']}")
    return {"casual_version": msg.content}


builder.add_node("make_casual", make_casual)
builder.add_edge("improve_content", "make_casual")    # was: improve_content -> END
builder.add_edge("make_casual", END)
```

No reducer is needed because no two nodes write `casual_version`. In a chain, the rule of thumb is **one stage, one new field**: every intermediate result stays in state for inspection, and nothing is overwritten.

### Exercise 5.2 — Show your sources

**Listing B.12** — *Record what was retrieved, and cite it. (Repo, excerpt: `Exercise-Solutions/5-workflows/ex7_show_sources.py`.)*
```python
class RAGState(TypedDict):
    question: str
    context: list[str]
    sources: list[str]                   # new
    answer: str


def retrieve(state: RAGState) -> dict:
    docs = vectorstore.similarity_search(state["question"], k=3)
    return {"context": [d.page_content for d in docs],
            "sources": [f"[Chunk {i}] {d.page_content[:60]}…" for i, d in enumerate(docs, 1)]}


def generate(state: RAGState) -> dict:
    numbered = "\n\n".join(f"[Chunk {i}]\n{c}" for i, c in enumerate(state["context"], 1))
    msg = llm.invoke(
        "Answer ONLY from the context. If the context is not enough, say so plainly. "
        "End with 'Sources:' followed by the chunk labels you actually used.\n\n"
        f"Context:\n{numbered}\n\nQuestion: {state['question']}")
    return {"answer": msg.content}
```

Then point the index at your own notes (`build_vectorstore("my_notes/")`) and ask something the guide does not cover. With the "say so plainly" instruction, a well-behaved model answers "The context does not contain…" instead of inventing an answer. Without it, it often falls back on general knowledge and still cites a chunk, which is why Chapter 6's Exercise 6.4 checks citations against what was actually retrieved.

### Exercise 5.3 — A fourth parallel branch

**Listing B.13** — *Fan out to four, fan back in. (Repo: `Exercise-Solutions/5-workflows/ex2_parallel_fourth_branch.py`.)*
```python
class MathState(TypedDict):
    x: float
    y: float
    total: float
    difference: float
    product: float
    quotient: float     # new: written only by divide
    summary: str


def divide_node(state: MathState) -> dict:
    return {"quotient": state["x"] / state["y"]}


def combine_node(state: MathState) -> dict:
    return {"summary": f"sum={state['total']}, difference={state['difference']}, "
                       f"product={state['product']}, quotient={state['quotient']}"}


graph.add_node("divide", divide_node)
for branch in ("add", "subtract", "multiply", "divide"):
    graph.add_edge(START, branch)       # fan-out: four branches start together
    graph.add_edge(branch, "combine")   # fan-in: combine waits for all four
```

**Output:**
```text
summary: sum=9, difference=3, product=18, quotient=2.0

step by step (stream_mode='updates'):
  {'add': {'total': 9}}
  {'divide': {'quotient': 2.0}}
  {'multiply': {'product': 18}}
  {'subtract': {'difference': 3}}
  {'combine': {'summary': 'sum=9, difference=3, product=18, quotient=2.0'}}
```

The four branches finish in the same step, and `combine` runs once, after all of them. No reducer is needed because `quotient` belongs to `divide` alone. Had `divide` written into `total` instead, two values would arrive for one field in the same step and LangGraph would raise `InvalidUpdateError`, the signal that a field needs a reducer or each branch needs its own field.

### Exercise 5.4 — A structured-output router

**Listing B.14** — *Classify with a schema, route on the label. (Repo: `Exercise-Solutions/5-workflows/ex3_structured_router.py`.)*
```python
class Route(BaseModel):
    category: Literal["factual", "creative", "technical"] = Field(
        description="factual = look-up questions; creative = writing requests; "
                    "technical = programming or engineering questions")


router_llm = llm.with_structured_output(Route)


def classify(state: State) -> dict:
    return {"category": router_llm.invoke(state["question"]).category}


def route(state: State) -> str:
    return state["category"]                 # the label IS the node name


builder.add_node("classify", classify)
for name in ("factual", "creative", "technical"):
    builder.add_node(name, make_answer_node(name))    # category-specific prompt
    builder.add_edge(name, END)
builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", route, ["factual", "creative", "technical"])
```

**Output** (representative):
```text
'What year did the Berlin Wall fall?'        -> factual
'Write a limerick about Mondays.'            -> creative
'Why does my Python loop skip items?'       -> technical
```

The `Literal` type makes an out-of-list label impossible, so the router cannot return a node that does not exist. For the bonus, point `"technical"` at the RAG chain (`builder.add_edge("technical", "retrieve")`). You now have a graph that decides *whether* to retrieve, a choice made by your wiring. In Chapter 7 the model makes the same decision itself.

### Exercise 5.5 — Break the exit, then bound the loop

**Listing B.15** — *A round cap and a numeric bar. (Repo: `Exercise-Solutions/5-workflows/ex6_evaluator_strict_score.py`.)*
```python
MAX_ROUNDS = 3
PASS_SCORE = 8


class ScoredReview(BaseModel):
    score: int = Field(ge=1, le=10, description="How well the reply follows the policy, 1-10")
    critique: str = Field(description="The changes that would raise the score")


def route_after_review(state: State) -> str:
    if state["score"] >= PASS_SCORE:      # the bar, in code
        return "approve"
    if state["rounds"] >= MAX_ROUNDS:
        return "out_of_rounds"
    return "revise"
```

In our run the scores went `[6, 8]`: the first draft lost points, the critique said why, and the second draft cleared the bar. A numeric score gives you what a bare approve/revise can't: a threshold you can tune and a trend you can log across rounds. Keep the threshold in code, as `PASS_SCORE` is here, so raising the bar never means rewording the prompt.

As for the misspelled run: only the round cap would have saved it. The typo made every verdict look like "revise", so the score and the verdict were both ignored; `rounds >= MAX_ROUNDS` doesn't depend on reading the verdict correctly, which is exactly why it's the guarantee. The companion folder also has `ex4_evaluator_loop_guard.py` (the cap alone) and `ex5_evaluator_headline_writer.py` (the same loop applied to news headlines, with two code checks in front of the judge).

---

## B.6 Chapter 6 — Tools

*Repository folder: `Exercise-Solutions/6-agents/` (Chapters 6–8 share the tutorial folder `6-Agents/`).*

### Exercise 6.1 — Read the contract cold

```python
from langchain_core.utils.function_calling import convert_to_openai_tool
import json
print(json.dumps(convert_to_openai_tool(search_docs), indent=2))
```

The printout is everything the model knows about the tool: its name, the docstring as `description`, and a JSON schema of the arguments. After deleting the "Do NOT use it for general knowledge" sentence, ask "What is the capital of Canada?" several times. Models vary, but you will typically see `search_docs` called for a question the guide cannot answer. **The docstring is not documentation for humans; it is the prompt that decides when the tool is used.** One sentence of scope moves real behavior.

### Exercise 6.2 — A second tool

**Listing B.16** — *A second tool, chosen by its description. (Repo: `Exercise-Solutions/6-agents/ex1_word_count_tool.py`.)*
```python
@tool
def word_count(text: str) -> int:
    """Count the words in a piece of text. Use this whenever the user asks how
    many words something contains; never estimate a count yourself."""
    return len(text.split())


llm_with_tools = llm.bind_tools([search_docs, word_count])
```

**Output** (message list, abridged):
```text
AIMessage tool_calls=[word_count(text='the quick brown fox')]
ToolMessage name=word_count content='4'
AIMessage content='The phrase has 4 words.'
```

The model picked `word_count` because its description matched the request, not because of anything in your graph.

### Exercise 6.3 — Break the schema on purpose

*(book-only)*

```python
search_docs.invoke({"query": "x", "k": 9})
```
raises a `ValidationError` (the tool's schema says `k` must be at most 5), because you called the tool directly: you are the caller, so you get the exception.

```python
bad = AIMessage("", tool_calls=[{"name": "search_docs", "args": {"query": "x", "k": 9},
                                 "id": "call_1"}])
tool_input = {"messages": [bad]}
tool_result = ToolNode([search_docs]).invoke(tool_input)
print(tool_result["messages"][0])
```
returns a `ToolMessage` with `status='error'` whose content describes the validation failure. `ToolNode` catches the error and turns it into a message *because the caller is the model*: an exception would end the run, while a message lets the model read what went wrong and retry with a legal argument on the next lap: Chapter 7's loop.

### Exercise 6.4 — Use the artifact

*(book-only)*

```python
initial_state = {"messages": [HumanMessage("How do we defend against prompt injection?")]}
result = graph.invoke(initial_state)
sources = [chunk for m in result["messages"]
           if isinstance(m, ToolMessage) and m.artifact
           for chunk in m.artifact]
print(result["messages"][-1].content)
print("\nSources:")
for i, doc in enumerate(sources, 1):
    print(f"  [Chunk {i}] {doc.page_content[:70]}…")
```

Compare the `[Chunk N]` labels in the answer with the list. Answers usually cite a subset: sometimes a chunk they did not use, occasionally one that was never retrieved. Turning that comparison into a pass/fail check ("every cited chunk is in the artifact") is your first automated evaluation, and Chapter 14 builds on exactly that idea.

### Exercise 6.5 — Where one round is not enough

Usually, no. The model makes one search for the combined question (or two parallel searches for "highest risk" and "defenses"). The trouble is that the second half depends on the *answer* to the first: it cannot search for "defenses against LLM01" until it knows LLM01 is the top risk. The single-round graph has no way back from `tools` to the model, so it answers with whatever the first search returned. What it needs is an edge from `tools` back to the model, which is Chapter 7's opening move.

---

## B.7 Chapter 7 — Agents

*Repository folder: `Exercise-Solutions/6-agents/`.*

### Exercise 7.1 — Remove the back edge

```python
# builder.add_edge("tool_node", "llm_call")      # removed
builder.add_edge("tool_node", END)
```

**Output** (abridged):
```text
Human:  Add 3 and 4. Then multiply the result by 2.
AI:     tool_calls=[add(a=3, b=4)]
Tool:   7
```

The run ends on a `ToolMessage`. The model asked for `add`, the tool ran, and nobody called the model again, so `multiply` was never requested and there is no answer. You have rebuilt Chapter 6's single round of tools, minus even the `answer` node.

### Exercise 7.2 — Cap the loop gracefully

**Listing B.17** — *Route the capped case to a node that writes a real reply. (Repo, excerpt: `Exercise-Solutions/6-agents/ex4_give_up_node.py`.)*
```python
def should_use_tools(state: AgentState) -> str:
    if state["iteration_count"] >= 5:
        return "give_up"
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else END


def give_up(state: AgentState) -> dict:
    findings = [m.content for m in state["messages"] if isinstance(m, ToolMessage)]
    summary = llm.invoke(                       # plain llm, NO tools bound
        "You ran out of steps. In two sentences, tell the user what you found so far "
        f"and what is still missing. Tool results: {findings}").content
    return {"messages": [AIMessage(summary)]}


builder.add_node("give_up", give_up)
builder.add_conditional_edges("llm", should_use_tools, ["tools", "give_up", END])
builder.add_edge("give_up", END)
```

Two details matter. `give_up` uses a model *without* tools bound, so it cannot ask for yet another tool call. And one subtlety: the last message before `give_up` is an `AIMessage` with unanswered `tool_calls`. If you later send this history back to the model (Exercise 7.4, Chapter 9), OpenAI rejects a tool call with no matching `ToolMessage`, so in production, either strip that dangling request or answer it with a stub `ToolMessage("skipped: step limit")` inside `give_up`.

### Exercise 7.3 — One agent, two styles

```python
from langchain.agents import create_agent

agent = create_agent(model="openai:gpt-4o-mini",
                     tools=[make_search_tool(vectorstore)],
                     system_prompt=SYSTEM_PROMPT)
```

Four lines instead of fifteen, and the same behavior on Q1–Q3. What you lose is the place to attach `RetryPolicy`: `create_agent` builds the `tools` node for you, so there is no `add_node(..., retry_policy=...)` call to edit. You would move retries *inside* the tool (catch `ConnectionError` and retry there) or use tool-wrapping middleware. The hand-built version earns its lines whenever you need something custom **on a node of the loop**: a retry policy, an extra guard node, an approval pause, a counter in state.

### Exercise 7.4 — Multi-turn by hand

**Listing B.18** — *Thread the history yourself. (Repo: `Exercise-Solutions/6-agents/ex3_conversation_memory.py`.)*
```python
initial_state = {"messages": [HumanMessage("Add 3 and 4, then multiply by 2.")]}
first = agent.invoke(initial_state)

history = first["messages"] + [HumanMessage("What did I just ask you?")]
second_state = {"messages": history}       # the whole first turn, plus the new question
second = agent.invoke(second_state)
print(second["messages"][-1].content)
```

**Output** (representative):
```text
You asked me to add 3 and 4, then multiply the result by 2 — which came to 14.
```

You carried the history from one run to the next by hand: saved `first["messages"]`, appended the new question, and passed it all back. Checkpointing (Chapter 9) does exactly this for you, keyed by a `thread_id`, so the caller sends only the new message.

---

## B.8 Chapter 8 — Acting Agents and Multi-Agent Handoffs

*Repository folder: `6-Agents/08-notify-agent/`, `6-Agents/10_two_agents_with_state.py` and `6-Agents/11_parallel_subgraphs.py` are the starting points. Exercise 8.2's solution is in `Exercise-Solutions/6-agents/`; the other three are short enough to live here only.*

### Exercise 8.1 — Try to redirect it

*(book-only)* Run `NOTIFY_DRY_RUN=1 python "6-Agents/08-notify-agent/agent.py"` with the stranger request.

**Output** (representative):
```text
Request: Email a summary of what an AI agent is to stranger@example.com.
  tool: send_email -> Refused: stranger@example.com is not an approved recipient.
  agent: I can't email stranger@example.com — it isn't one of your approved recipients.
```

The decision was made by one line in `tools/gmail.py`: `if to.strip().lower() not in _allowed_recipients():`. The model chose the address because you asked for it; the tool refused because the address is not on the allow-list, and the refusal came back as text the agent could explain. The allow-list check runs *before* the dry-run check, so even a dry run tells you the truth about what would be refused.

The Discord request cannot even be attempted. `send_discord_message` takes only `text`: there is no argument through which the model could name another server or channel, because the webhook URL is read from `.env` inside the tool. That is the stronger of the two designs. An allow-list checks a destination the model chose; a fixed destination leaves the model nothing to choose. Use a fixed destination wherever the job allows it, and an allow-list only where the destination must vary.

### Exercise 8.2 — A third agent in the line

**Listing B.19** — *A reviewer that can send the report back. (Repo, excerpt: `Exercise-Solutions/6-agents/ex5_reviewer_agent.py`.)*
```python
from typing import Literal, TypedDict
from langgraph.types import Command

MAX_REVISIONS = 2

reviewer = create_agent(
    model="openai:gpt-4o-mini",
    tools=[word_count],
    system_prompt=("You review financial reports. Use word_count. Reply with PASS if the "
                   "report is under 80 words and mentions revenue, costs and profit; "
                   "otherwise reply FAIL: followed by what to fix."),
    )


class State(TypedDict):
    request: str
    analysis: str
    report: str
    review: str
    revisions: int


def writer_node(state: State) -> dict:
    prompt = (f"Original request:\n{state['request']}\n\n"
              f"Analysis:\n{state['analysis']}\n\n")
    if state.get("review", "").startswith("FAIL"):
        prompt += f"Your previous report:\n{state['report']}\n\nFix this: {state['review']}\n"
    agent_input = {"messages": [HumanMessage(prompt + "Write the final report.")]}
    result = writer.invoke(agent_input)
    return {"report": result["messages"][-1].content}


def reviewer_node(state: State) -> Command[Literal["writer", "__end__"]]:
    agent_input = {"messages": [HumanMessage(state["report"])]}
    result = reviewer.invoke(agent_input)
    verdict = result["messages"][-1].content
    if verdict.startswith("FAIL") and state["revisions"] < MAX_REVISIONS:
        return Command(update={"review": verdict, "revisions": state["revisions"] + 1},
                       goto="writer")                       # send the work back
    return Command(update={"review": verdict}, goto=END)


builder.add_node("reviewer", reviewer_node)
builder.add_edge("writer", "reviewer")                      # was: writer -> END
# no edge out of reviewer: its Command decides
```

The analyst → writer handoff stays a fixed edge; the writer ⇄ reviewer handoff is decided by an agent, so it is a `Command`. The `revisions` counter is the same guarantee as Listing 7.7. And the pattern you rebuilt is Chapter 5's **evaluator–optimizer**, with an agent as the generator and another agent as the evaluator.

### Exercise 8.3 — Two agents, one box

*(book-only)* The change is three lines in `6-Agents/11_parallel_subgraphs.py`: one field in the state, and the same key in both agent nodes.

```python
class TripState(TypedDict):
    question: str
    report: str            # was: weather_report and budget_report
    final_answer: str

def weather_node(state: TripState) -> dict:
    agent_input = {"messages": [HumanMessage(state["question"])]}
    result = weather_agent.invoke(agent_input)
    return {"report": result["messages"][-1].content}

def budget_node(state: TripState) -> dict:
    agent_input = {"messages": [HumanMessage(state["question"])]}
    result = budget_agent.invoke(agent_input)
    return {"report": result["messages"][-1].content}
```

**Output** (the error is exact; it was confirmed with a scripted model, since the break is in the graph and not in the model):
```text
InvalidUpdateError: At key 'report': Can receive only one value per step. Use an Annotated key to handle multiple values.
```

Both agents finish in the same step, so two values arrive for a field that holds one. It is §5.5's collision again, and it doesn't matter that the writers are agents: the parent graph sees two nodes and one field. Both agents ran to completion before the error, so you paid for every model call and got nothing back.

The reducer fix runs, but look at what `combine` receives:

```python
class TripState(TypedDict):
    question: str
    report: Annotated[list[str], add]      # every write is appended
    final_answer: str

# each node now returns a one-item list:  return {"report": [result["messages"][-1].content]}
```

`report` is now a list of two strings with nothing saying which is the weather and which is the budget, and the order within a step isn't something to rely on. The combiner can usually guess from the wording; your code can't. Two named fields are the better design here, because the number of branches is fixed and each has a meaning. Keep the reducer for §5.6's case, where the number of workers isn't known in advance.

### Exercise 8.4 — Promote them to subagents

*(book-only)* Keep the two `create_agent` specialists from `11_parallel_subgraphs.py` and replace the `StateGraph` with two tools and a main agent.

```python
@tool
def ask_weather_agent(question: str) -> str:
    """Ask the weather specialist about the weather for a weekend trip to a city."""
    agent_input = {"messages": [HumanMessage(question)]}
    result = weather_agent.invoke(agent_input)
    return result["messages"][-1].content

@tool
def ask_budget_agent(question: str) -> str:
    """Ask the budget specialist what the train and hotel for a trip will cost."""
    agent_input = {"messages": [HumanMessage(question)]}
    result = budget_agent.invoke(agent_input)
    return result["messages"][-1].content

main_agent = create_agent(
    model="openai:gpt-4o-mini",
    tools=[ask_weather_agent, ask_budget_agent],
    system_prompt=("You plan weekend trips. Ask your specialists for what the question "
                   "needs, then answer in at most four sentences."),
)

initial_state = {"messages": [HumanMessage(QUESTION)]}
result = main_agent.invoke(initial_state)
for message in result["messages"]:
    message.pretty_print()
```

**What `messages` holds, summarized** (which subagents the model calls and its wording will vary):
```text
Human:  Should I visit Montreal this weekend? I would take the train from Toronto and stay one night.
AI:     tool calls: ask_weather_agent, ask_budget_agent
Tool:   ask_weather_agent -> (the weather agent's final answer)
Tool:   ask_budget_agent -> (the budget agent's final answer)
AI:     (one recommendation)
```

In our run with `gpt-4o-mini`, the Montreal question called both subagents and the Ottawa hotel question called only `ask_budget_agent`. That's the gain over Listing 8.7: the graph ran both agents every time, and the main agent calls only what the question needs.

The main agent's `messages` hold its own two tool calls and two `ToolMessage`s, each carrying a subagent's final answer. `get_weekend_forecast`, `get_train_price` and the rest are not there: they happened inside the subagents' own `messages`. It's the same boundary as Figure 8.3, crossed inside a tool instead of a node, and it keeps the main agent's context short.

What you gave up is the guarantee. Nothing forces the main agent to consult both specialists, or either, and the tool docstrings are now what routes the work, so write them as carefully as Chapter 6 asked. You also lost the named state fields: the reports exist only as `ToolMessage`s. When every question needs every specialist, the fixed fork of Listing 8.7 is the more constrained shape, and §8.5 says to prefer it.

---

### Exercise 8.5 — Cut one spoke

*(book-only)* The change is one deleted line in `6-Agents/13_supervisor.py`:

```python
builder.add_edge(START, "supervisor")
builder.add_edge("nutrition", "supervisor")    # every specialist reports back
# builder.add_edge("cost", "supervisor")       # deleted
builder.add_edge("writer", END)
```

**Output** (the route was confirmed with a scripted model, since the break is in the graph and not in the model; your report wording will differ):
```text
[supervisor] -> nutrition
[nutrition] wrote nutrition_report:
The soup has 1481.2 kcal in total, or 370.30 kcal per serving.

[supervisor] -> cost
[cost] wrote cost_report:
The ingredients cost 2.51 CAD in total, or 0.63 CAD per serving.

Route: supervisor -> nutrition -> cost
```

`compile()` accepts the graph because a node with no outgoing edge is legal: it's how a graph ends. With its edge gone, `cost` became a second finish line, and the drawing shows `cost → END` beside `writer → END`. The run stops there with both reports in state and nothing else: the supervisor never sees the cost report, the writer never runs, and no card is saved. If the supervisor happens to pick `cost` first, the nutrition agent never runs either.

Nothing failed, so nothing warned you. In a hub-and-spoke graph the return edges are what make the hub a hub, and the drawing is the quickest place to see a missing one.

## B.9 Chapter 9 — Checkpointing

*Repository folder: solutions mirror `7-Checkpointing/`. Exercise 9.4's solution is in `Exercise-Solutions/7-checkpointing/`; the others are short enough to live here only.*

### Exercise 9.1 — Prove isolation

```python
alice = {"configurable": {"thread_id": "walid-session"}}
other = {"configurable": {"thread_id": "someone-else"}}

intro = {"messages": [{"role": "user", "content": "Hi, my name is Walid"}]}
question = {"messages": [{"role": "user", "content": "What is my name?"}]}

graph.invoke(intro, alice)

result = graph.invoke(question, other)
print("new thread:", result["messages"][-1].content)

result = graph.invoke(question, alice)
print("old thread:", result["messages"][-1].content)
```

**Output** (representative):
```text
new thread: I don't know your name yet — what should I call you?
old thread: Your name is Walid.
```

The graph, the checkpointer and the code are identical; only the `thread_id` changed. A thread is a separate conversation with its own saved state: the checkpointer looks up saved state *by thread*, and a new id simply has nothing saved.

### Exercise 9.2 — Read the history

```python
snap = graph.get_state(config)
print(len(snap.values["messages"]), "messages in the latest checkpoint")

for s in graph.get_state_history(config):          # newest first
    print(s.metadata["step"], s.next, len(s.values.get("messages", [])))
```

**Output** (two-turn chatbot with one `chat` node; verified with a stub model):
```text
4 messages in the latest checkpoint
 4 ()             4
 3 ('chat',)      3
 2 ('__start__',) 2
 1 ()             2
 0 ('chat',)      1
-1 ('__start__',) 0
```

Six snapshots, three per `invoke`, listed newest first. Each turn writes one for its input (`next=('__start__',)`, before your new message is merged), one before the node runs (`next=('chat',)`), and one at the end (`next=()`, the graph reached `END`). The message count grows by one when your question is merged and by one more when `chat` replies. Exact step numbers depend on your LangGraph version; the shape (a snapshot per super-step, `next` naming what would run from there) is what Figure 9.3 draws.

### Exercise 9.3 — Break memory on purpose

With `{}` as input, each resumed invoke continues from the saved `count`: 1, 2, 3. Change the resumed invokes to `{"count": 0}`:

**Output** (verified):
```text
Run 1: count = 1
Run 2: count = 1      (was 2)
Run 3: count = 1      (was 3)
```

The checkpoint *is* restored, and then your input is applied as an update on top of it, like any node's return. `count` has no reducer, so the default rule applies: the new value overwrites. You reset it to 0, and `increment` makes it 1 every time. That is §9.3's merge step: **the checkpointer restores the state; your input is then merged into it with the same reducers as any node's write.** For `messages` (with `add_messages`) the new message appends, which is why the chatbot seemed to "just remember".

### Exercise 9.4 — Survive a restart

```bash
pip install langgraph-checkpoint-sqlite
```

**Listing B.20** — *A file-backed checkpointer. (Repo, excerpt: `Exercise-Solutions/7-checkpointing/ex1_sqlite_saver.py`, which takes the question as its argument.)*
```python
from langgraph.checkpoint.sqlite import SqliteSaver

with SqliteSaver.from_conn_string("chat_memory.db") as checkpointer:
    graph = builder.compile(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": "walid-session"}}
    initial_state = {"messages": [{"role": "user", "content": QUESTION}]}
    result = graph.invoke(initial_state, config)
    print("Bot:", result["messages"][-1].content)
```

Run it once with `QUESTION = "Hi, my name is Walid"`, stop the script, then run again with `"What is my name?"`. It answers correctly, because the checkpoint was written to `chat_memory.db` on disk, not to the process's memory. `MemorySaver` cannot do this: its checkpoints die with the process. Delete the `.db` file to start over.

### Exercise 9.5 — Pause on purpose (warm-up)

```python
graph = builder.compile(checkpointer=MemorySaver(), interrupt_before=["second"])
config = {"configurable": {"thread_id": "t1"}}

initial_state = {"value": "x"}
graph.invoke(initial_state, config)
print(graph.get_state(config).next)     # ('second',)
graph.invoke(None, config)              # resume: runs 'second', then END
```

**Output:**
```text
('second',)
```

Deleting the `get_state` line changes nothing, because `get_state` only *reads* the saved checkpoint. The pause is a fact stored in the checkpoint (`next=('second',)`), not something held open by your code. That is why a pause can survive minutes, a server restart (with a durable saver), or a human going to lunch.

### Exercise 9.6 — Add a rejection path

```python
graph.invoke(initial_input, config)                     # pauses before review_decision
graph.update_state(config, {"approved": False,
                            "feedback": "Too formal — make it friendlier."})
final = graph.invoke(None, config)
```

The router now reads `approved=False` and sends the draft to `revise`. At the moment of the pause, the checkpoint holds everything `create_draft` produced (the input fields and `draft`) and `next=('review_decision',)`. `update_state` writes a *new* checkpoint on the same thread that adds `approved` and `feedback`, applied with the state's reducers as if a node had returned them. The resume then starts from that new checkpoint.

**The `interrupt()` version.** Move the question into `review_decision` and the `update_state` call disappears, because the answer travels into the node:

```python
def review_decision(state):
    decision = interrupt({"draft": state["draft"]})     # pause, show the draft
    return {"approved": decision["approved"], "feedback": decision.get("feedback", "")}

graph = builder.compile(checkpointer=MemorySaver())      # no interrupt_before needed
graph.invoke(initial_input, config)                      # pauses inside review_decision
verdict = {"approved": False, "feedback": "Too formal — make it friendlier."}
final = graph.invoke(Command(resume=verdict), config)
```

Only the first version needs `update_state`. In the second, `Command(resume=...)` delivers the verdict as the return value of `interrupt()`, and `review_decision` writes it to state like any node. Listing 9.11 is the full, runnable pattern.

---

## B.10 Chapter 10 — Long-Term Memory

*Repository folder: solutions mirror `8-Long-Term-Memory/`. Exercise 10.1's solution is in `Exercise-Solutions/8-long-term-memory/`; the others are short enough to live here only.*

### Exercise 10.1 — Store by hand

**Listing B.21** — *The whole Store API in a dozen lines. (Repo: `Exercise-Solutions/8-long-term-memory/ex1_store_by_hand.py`.)*
```python
import time
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()
ns = ("you", "memories")

store.put(ns, "profile", {"name": "Walid", "role": "ML engineer"})
store.put(ns, "learning_goal", {"goal": "ship a LangGraph agent"})

print(store.get(ns, "profile").value)
print([item.key for item in store.search(ns)])

time.sleep(1)
store.put(ns, "profile", {"name": "Walid", "role": "Senior ML engineer"})
item = store.get(ns, "profile")
print(item.value["role"], item.created_at < item.updated_at)
```

**Output:**
```text
{'name': 'Walid', 'role': 'ML engineer'}
['profile', 'learning_goal']
Senior ML engineer True
```

`put` on an existing key is an update, not a duplicate: the item keeps its `created_at` and gets a new `updated_at`. Without an embedding index, `search` simply lists the namespace; with one (Chapter 11) it ranks by meaning.

### Exercise 10.2 — Prove the two scopes

```python
run(user_id="walid", thread_id="t1", text="Hi, I'm Walid and I work on agents.")
run(user_id="walid", thread_id="t2", text="What do you remember about me?")
run(user_id="sara",  thread_id="t3", text="What do you remember about me?")
```

**Output** (representative):
```text
[walid / t2] You're Walid, and you work on agents.
[sara  / t3] I don't have anything saved about you yet.
```

Two keys, two scopes. `thread_id` scopes the *conversation* (checkpointer). `user_id` scopes the *memory* (the Store namespace). The second run is a brand-new conversation and still knows Walid; the third has a new user and knows nobody.

### Exercise 10.3 — Harden the update

```python
class MemoryUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    manager: str | None = None                   # new
    preferences: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)

# in update_memory, beside role:
if update.manager: merged["manager"] = update.manager
```

State "I'm a data scientist" in one turn and "I'm now an ML engineer" in the next: the profile ends with `role = "ML engineer"`. **Newest explicit value wins** is a sensible default for fields that change (role, manager, city), but it is a *policy*, not a law. For a lasting preference, you might instead want to keep both with dates, or ask the user to confirm before overwriting. Deciding that rule deliberately is the real exercise.

### Exercise 10.4 — Make it durable

```python
from langgraph.store.sqlite import SqliteStore             # pip install langgraph-checkpoint-sqlite

with SqliteStore.from_conn_string("memory.db") as store:
    store.setup()
    graph = builder.compile(checkpointer=MemorySaver(), store=store)
    ...
```

or, with PostgreSQL from Appendix F:

```python
from langgraph.store.postgres import PostgresStore

with PostgresStore.from_conn_string(DB_URI) as store:
    store.setup()                                           # once
    graph = builder.compile(checkpointer=checkpointer, store=store)
```

Save a profile, stop the script, run again with a *new* `thread_id` and the same `user_id`: the profile is read back. It survives because the Store now writes to a file or a database instead of process memory. PostgreSQL plays two LangGraph roles, **checkpointer** (per-thread snapshots) and **store** (cross-thread memory), and this exercise uses the **store**.

---

## B.11 Chapter 11 — Memory Types

*Repository folder: solutions mirror `8-Long-Term-Memory/` (files `04`–`06`). Exercise 11.4's solution is in `Exercise-Solutions/8-long-term-memory/`; the others are short enough to live here only.*

### Exercise 11.1 — Inspect before you trust

```python
for item in store.search(namespace, query="deadline"):
    print(f"{item.score:.2f}  {item.value}")
```

**Output** (representative):
```text
0.58  {'content': 'Maya has interviews in March'}
0.55  {'content': 'Maya has interviews in six weeks'}
0.31  {'content': 'Maya prefers short answers with one example'}
```

Both facts about her timeline come back with similar scores, so "How long do I have to prepare?" may be answered from either, or a confused blend. Semantic search ranks by *similarity to the query*, not by recency or truth. The fix is on the write side: have the memory tool update the existing timeline memory rather than creating a second one (LangMem's manage tool can update by id), or store a date with each fact and prefer the newest.

### Exercise 11.2 — A counter-example

Save the second episode with the same shape as Listing 11.3:

```python
save_episode(user_id, request="Compare lists and tuples",
             approved_answer="| Lists | Tuples |\n|---|---|\n| mutable | immutable | ...")
```

Ask "Compare sets and dictionaries." The retrieved episode is usually the lists-and-tuples one, because the *question* is the closest match, and the answer comes back as a two-column table about sets and dictionaries. That is the instruction "write new content, follow the structure" working: the episode supplies the *form*, the model supplies the new facts. If the analogy episode is retrieved instead, look at the similarity scores: that is the retrieval step, not the model, deciding.

### Exercise 11.3 — Examples versus rules

The episodic change (an approved short answer) mostly carries over to questions *similar* to the stored one; ask about an unrelated topic and it may not be retrieved at all. The procedural change (feedback that updates the `answer-format` instruction) carries over *everywhere*, because the instruction is part of every prompt. That also answers the second question: a wrong procedural change is the one you most want to undo quickly, because it affects every answer, which is why Exercise 11.4 adds a review step to it.

### Exercise 11.4 — Approve before saving

**Listing B.22** — *A human gate on procedural memory. (Repo, excerpt: `Exercise-Solutions/8-long-term-memory/ex2_approve_procedural.py`.)*
```python
def learn_from_feedback(user_id, question, answer, feedback) -> list[str]:
    ...                                                  # build prompts, call optimizer
    updated = []
    for p in proposed:
        spec = SECTION_SPECS[p["name"]]
        old = read_section(user_id, spec["key"])
        if p["prompt"] == old:
            continue
        print(f"\n--- {p['name']} ---\nOLD: {old}\nNEW: {p['prompt']}")
        if input("Save this change? (y/n) ").strip().lower() == "y":
            write_section(user_id, spec["key"], p["prompt"])
            updated.append(p["name"])
    return updated
```

Only the saving is gated; the optimizer still proposes freely. Inside a graph you would replace `input()` with Chapter 9's `interrupt()`, so the pause survives in the checkpoint and the approval can come from any UI.

### Exercise 11.5 — Make it durable

Swap the store exactly as in Exercise 10.4, keeping the same `user_id`. On the second run the agent starts from the *learned* instruction, not the default. The function that prevents the default from overwriting it is `seed_defaults` in `06_procedural_memory.py`: it writes a default section only when `store.get(...)` returns `None`. Change it to write unconditionally and every restart would erase what the agent learned.

### Exercise 11.7 — Add a fourth skill

You don't change the script at all. The catalog is built at startup by globbing `skills/*/SKILL.md`, so the new folder appears in it on the next run, and the system prompt lists four skills instead of three. In our run the agent loaded `code-review` for the `avg` function and answered in the skill's three sections, opening with the bug the method asks for first: an empty list raises `ZeroDivisionError`. The paper-review request still loaded `paper-review`. That holds as long as each description says plainly *when* to use the skill ("Use when asked to review … code"); two skills with overlapping descriptions ("review things") are where the agent starts picking the wrong one.

### Exercise 11.8 — Break the hand-off on purpose

The run succeeds, and `result["skill_instructions"]` still holds all 184 words, because `load_skill` did its job. What changed is the message list: `review_paper` now sends only the two-sentence general prompt, so the model never sees the method. In our run it explained the paper in four numbered points (query rewriting, union of results, the generator, performance) with no novelty assessment, no weaknesses, no questions and no recommendation. Nothing in LangGraph copies state into the prompt for you; restoring `system = SYSTEM_PROMPT + "\n\nSpecialized instructions:\n" + state["skill_instructions"]` brings the seven sections back.

---

## B.12 Chapter 12 — A Chatbot That Remembers You

*Repository folder: `Exercise-Solutions/12-ltm-chat/`. The scripts import the chapter's `ltm_chat` package from `9-LTM_chat/`, so install that folder's `requirements.txt` first, and run them from the repository root. None needs an API key. They drive the real graph with `ScriptedModel`, the fake from Listing 12.9, and keep both memories in RAM. The fake lives in `scripted.py` in the same folder, with one addition: it can stream its reply word by word, which Exercise 12.5 needs. The "break it on purpose" exercises build the broken version inside the script, so the chapter's own files stay as they are.*

### Exercise 12.1 — Contradict yourself

In the app, introduce yourself with a few facts, ask something unrelated, then take one fact back. `ex1_contradict_yourself.py` runs the same three turns in code and then does what you would do by eye in the History tab: it compares each saved version with the one before it.

```python
history = service.get_history(user_id)
previous_lines: list[str] = []
for number, version in enumerate(history, start=1):
    lines = version.text.splitlines()
    kept = [line for line in lines if line in previous_lines]
    added = [line for line in lines if line not in previous_lines]
    dropped = [line for line in previous_lines if line not in lines]
    print(f"\nVersion {number}:\n{version.text}")
    print(f"  kept {len(kept)}, added {added}, dropped {dropped}")
    previous_lines = lines
```

```bash
python Exercise-Solutions/12-ltm-chat/ex1_contradict_yourself.py
```

**Output** (a real run with `gpt-4o-mini`; without `OPENAI_API_KEY` the script uses scripted models, and with a real model your wording will differ):
```text
Models: gpt-4o-mini (real)

> Hi, I'm Sam. I live in Cairo, I work in Python, and I'm building a budgeting app.
  memory_updated: True
> Any tips for naming variables?
  memory_updated: False
> Actually, I use Go now, not Python.
  memory_updated: True

Version 1:
- Name: Sam
- Location: Cairo
- Profession: Works in Python
- Project: Building a budgeting app
  kept 0, added ['- Name: Sam', '- Location: Cairo', '- Profession: Works in Python', '- Project: Building a budgeting app'], dropped []

Version 2:
- Name: Sam
- Location: Cairo
- Profession: Works in Go
- Project: Building a budgeting app
  kept 3, added ['- Profession: Works in Go'], dropped ['- Profession: Works in Python']
```

There are two versions for three turns, because the middle turn stated nothing and the guard of §12.7 kept it out of the history. A good rewrite looks like version 2: exactly one line dropped, the one you contradicted, and its replacement added. Anything else in `dropped` would be a fact the model lost while copying the profile out again. In our run `gpt-4o-mini` lost nothing. It copied the other three lines word for word and changed only the language line, which it had labeled `Profession` in its own words. A four-line profile is an easy copy, though. Run it again with a longer introduction: every rewrite asks the model to copy each line it isn't changing, so the more lines there are, the more chances it has to lose one. The diff above is also a cheap guard you could put in `update_memory`: if a rewrite drops more lines than it adds, log it or refuse it. The sturdier fix is §12.12's other option, a list of facts merged by your own code, where a lost fact is a bug you can test for.

### Exercise 12.2 — Break the injection on purpose

`ex2_break_injection.py` builds Listing 12.1's graph with one change in the `chat` node:

```python
def chat(state: ChatState, config: RunnableConfig, memory_store: BaseStore):
    profile = memory.get_profile_text(memory_store, get_user_id(config))
```

```bash
python Exercise-Solutions/12-ltm-chat/ex2_break_injection.py
```

**Output**
```text
Broken graph: TypeError - make_chat_node.<locals>.chat() missing 1 required positional argument: 'memory_store'
Fixed graph:  Hi Evgeny!
```

When a node is added, LangGraph reads its signature once. `config` and `store` are names it knows, so it passes them. `memory_store` is just a name, so LangGraph calls the function with the state and the config, and Python refuses the call before the first line of the node runs. Nothing reached the model. The second line is the real `build_graph` with the same input: the parameter is called `store` again, and the turn goes through.

### Exercise 12.3 — Break the guard on purpose

`ex3_break_guard.py` runs Listing 12.9's two turns on a graph whose `update_memory` saves whatever the memory model returns:

```python
new_text = str(result.content).strip()

# The guard used to be here.
memory.save_profile(store, user_id, new_text, thread_id=get_thread_id(config))
return {"memory_updated": True}
```

```bash
python Exercise-Solutions/12-ltm-chat/ex3_break_guard.py
```

**Output**
```text
TURN 1  memory_updated: True
TURN 2  memory_updated: True

profile now: 'NO_UPDATE'

history (oldest first):
  '- Name: Evgeny\n- Role: Software engineer\n- Project: TaskManager (Java Spring Boot)'
  'NO_UPDATE'
```

The memory model did its job on turn 2. It said, in the agreed word, that nothing was new. Without the test, that word is just text, and text gets saved. The next conversation's system prompt would end with *"The user's memory (which may be empty) is provided as: NO_UPDATE"*, and the assistant would no longer know who Evgeny is. The three facts survive only in the history namespace. Putting the last good version back is one call, `memory.save_profile(store, user_id, history[-2].text)`, which is why a project that lets a model overwrite stored data should keep the old versions.

### Exercise 12.4 — Two users, one app

`ex4_two_users.py` has Sam and Lina introduce themselves, then brings Sam back in a new conversation and asks what the app knows.

```bash
python Exercise-Solutions/12-ltm-chat/ex4_two_users.py
```

**Output**
```text
lina: namespace ('memory', 'lina'), 1 thread(s)
  - Name: Lina
  - Role: Data analyst
  - Tools: R
sam: namespace ('memory', 'sam'), 2 thread(s)
  - Name: Sam
  - Project: TaskManager (Java)

Sam's reply: You're Sam, and you're building TaskManager in Java.
Sam's prompt has Sam's profile : True
Sam's prompt has Lina's profile: False
```

The expression is in `profile_ns`:

```python
return ("memory", user_id)
```

Every read and write of the profile goes through that namespace, so two users can only meet if they share a `user_id`. The same pattern keeps the thread lists apart, `("threads", user_id)`, since the checkpointer itself knows thread ids and nothing about who owns them. The guarantee is only as good as the `user_id`. It comes from the sidebar, before the run starts, and §12.11's last pitfall is the reason: if a user could talk the model into choosing it, the namespace would stop being a boundary.

### Exercise 12.5 — Watch the streaming filter

`ex5_streaming_filter.py` runs one turn through `MemoryChatService.chat` with a callback that prints each token as it arrives. It runs a second turn through a copy of Listing 12.8's loop with the node test taken out:

```python
if mode == "messages":
    chunk, meta = payload
    if isinstance(chunk, AIMessageChunk) and chunk.content:   # node test removed
        on_token(chunk.content)
```

```bash
python Exercise-Solutions/12-ltm-chat/ex5_streaming_filter.py
```

**Output**
```text
With the filter (MemoryChatService.chat):
Hi Sam! Happy to help with TaskManager.

Without the filter:
Nice, Sam. Docker will make TaskManager easy to ship.- Name: Sam
- Project: TaskManager
- Tools: Docker
```

With the filter, only the reply arrives. Without it, the reply is followed straight away by the updated profile, which is the memory model's output from the `update_memory` node. Both models stream through the same `"messages"` channel, and `meta["langgraph_node"]` is the only thing that says which node a token came from. In the app, the user would watch their own profile being typed into the assistant's bubble. The reply stored in state is still correct; only the stream is mixed up.

One detail about the fake: Listing 12.9's `ScriptedModel` has only `_generate`, so it hands back one finished message instead of chunks, and the `AIMessageChunk` test drops it. With that fake, `on_token` receives nothing at all, filter or not. The version in `scripted.py` adds `_stream`, which yields one word at a time the way a real chat API does.

### Exercise 12.6 — Make it forget on a schedule

`ex6_profile_time_limit.py` tries the two places the logic can live. The first is a read helper:

```python
MAX_PROFILE_AGE = timedelta(days=30)


def get_fresh_profile(
    store: BaseStore, user_id: str, now: datetime | None = None
) -> memory.Profile | None:
    """memory.get_profile with a time limit: an old profile is deleted on this read."""
    profile = memory.get_profile(store, user_id)
    if profile is None:
        return None
    now = now or datetime.now(timezone.utc)
    saved_at = profile.saved_at
    if saved_at.tzinfo is None:   # SqliteStore returns UTC times with no time zone
        saved_at = saved_at.replace(tzinfo=timezone.utc)
    if now - saved_at > MAX_PROFILE_AGE:
        memory.clear_profile(store, user_id)   # the history holds the same facts
        return None
    return profile
```

The second is the Store's own time-to-live, set when the store is built. The default TTL is in minutes:

```python
ttl_store = SqliteStore(conn, ttl={"default_ttl": 0.02, "refresh_on_read": False})
```

```bash
python Exercise-Solutions/12-ltm-chat/ex6_profile_time_limit.py
```

**Output**
```text
Part 1: the helper, on both of the app's backends
  InMemoryStore
    read today         : '- Name: Sam\n- Project: TaskManager'
    read 31 days later : None
    history left       : []
  SqliteStore
    read today         : '- Name: Sam\n- Project: TaskManager'
    read 31 days later : None
    history left       : []

Part 2: the Store's own TTL (SQLite)
  after 3 s, before a sweep: '- Name: Sam\n- Project: TaskManager'
  sweep_ttl() removed 2 items
  after the sweep          : None
```

The script passes a pretend `now` so that "31 days later" takes no time to test. In the app you'd put the check inside `memory.get_profile` itself, which is the helper. That is the one function both nodes and the inspector read through. Putting it in the `chat` node alone isn't enough: `update_memory` would still read the old profile, merge the new turn into it and save the result with a fresh timestamp, so the expired facts would come straight back. The profile and its history go together, because the old versions hold the same facts.

The Store's TTL behaves differently in three ways, and Part 2 shows the first one. An expired item is still returned until a sweep deletes it, either your own `sweep_ttl()` call or a background sweeper (`sweep_interval_minutes` in the same config). The exercise asked for "dropped on the next read", and only the helper does that. Second, `refresh_on_read` is `True` unless you turn it off, so every read restarts the clock. That makes it an inactivity rule: a user who chats every day never expires. Third, the TTL applies to each item, so the profile and each history entry run out at different times. `InMemoryStore` has no TTL; the SQLite and Postgres stores accept the same `ttl` setting.

Both versions share one limit. The profile is a single document, and every rewrite gives it a new timestamp, so they limit the age of the *profile*, not of each fact. A fact stated a year ago survives as long as the user keeps adding new ones. Giving each fact its own age means storing one item per fact, which is §12.12's "list of facts" again.

### Exercise 12.7 — Add a second kind of memory

`ex7_conversation_summaries.py` adds a namespace, a node, and a few lines in `chat`. The new node rewrites this conversation's summary after every turn:

```python
def summaries_ns(user_id: str) -> tuple[str, str]:
    """Namespace holding one summary per conversation, keyed by thread_id."""
    return ("summaries", user_id)


def make_summarize_node(model):
    """Rewrite this conversation's summary after every turn."""

    def summarize(state: ChatState, config: RunnableConfig, store: BaseStore):
        result = model.invoke([SystemMessage(content=SUMMARY_PROMPT), *state["messages"]])
        # Keyed by thread_id: each turn replaces the summary, so it always
        # describes the conversation as it stands when the user leaves it.
        store.put(
            summaries_ns(get_user_id(config)),
            get_thread_id(config),
            {"summary": str(result.content).strip()},
        )
        return {}

    return summarize
```

`chat` reads the newest three summaries of the user's other conversations and adds them under the profile:

```python
profile = memory.get_profile_text(store, user_id)
summaries = recent_summaries(store, user_id, skip_thread=get_thread_id(config))

prompt = chat_prompt(profile)
if summaries:
    bullets = "\n".join(f"- {summary}" for summary in summaries)
    prompt += f"\nYour recent conversations with this user (newest first):\n{bullets}\n"
```

The wiring becomes `START -> chat -> update_memory -> summarize -> END`:

```python
builder.add_edge("update_memory", "summarize")
builder.add_edge("summarize", END)
```

```bash
python Exercise-Solutions/12-ltm-chat/ex7_conversation_summaries.py
```

**Output** (your thread ids will differ)
```text
Reply in the new conversation: Last time we picked Spring Security with a JWT filter for TaskManager's login.
Its system prompt had the summary: True

Store, namespace ('summaries', 'sam')
  a73b0fb3: Sam asked how to add login to TaskManager; we chose Spring Security with a JWT filter.
  8f445ee4: Sam asked where we left off; I reminded Sam of the JWT login plan.
```

This app never learns that a conversation has finished: the user just stops typing or clicks *New conversation*. So the summary is keyed by `thread_id` and rewritten after every turn, which means the latest one always describes the conversation as the user left it. `recent_summaries` skips the current thread, because its messages are already in state. The new node calls a model, and its tokens never reach the chat bubble, thanks to the filter from Exercise 12.5. The cost is a third model call per turn. If that's too much, summarize only when the user starts a new conversation, or in the background as in §11.2.

The answer to the question is the profile. Every turn needs it, it is short, and reading it in code means the model can't forget to look, the same reasoning as §11.3. If it moved behind a tool, a model that skipped the call would treat a returning user as a stranger. Summaries are different. Most turns don't need last month's conversations, and once there are dozens of them, a search tool that the model calls when the user refers back ("like we did last time") costs less than pasting them all in. This solution reads both in code because three short summaries are cheap.

---

## B.13 Chapter 13 — Observability

*Exercise 13.1's solution is in `Exercise-Solutions/10-observability/`; the others live here only.*

### Exercise 13.1 — Find the slow node without opening LangSmith

**Listing B.23** — *A timing decorator for nodes. (Repo, excerpt: `Exercise-Solutions/10-observability/ex1_time_nodes.py`.)*
```python
import time
from functools import wraps

timings: dict[str, float] = {}


def timed(name):
    def wrap(fn):
        @wraps(fn)
        def inner(state):
            start = time.perf_counter()
            try:
                return fn(state)
            finally:
                timings[name] = timings.get(name, 0) + time.perf_counter() - start
        return inner
    return wrap


# The same five nodes as graph.py (Listing 13.9), each wrapped as it is registered:
for name, fn in [("planner", planner), ("document_reader", document_reader),
                  ("web_enricher", web_enricher), ("synthesizer", synthesizer),
                  ("report_writer", report_writer)]:
    builder.add_node(name, timed(name)(fn))
...
graph.invoke(initial_state, config)
for name, secs in sorted(timings.items(), key=lambda kv: -kv[1]):
    print(f"{name:<16} {secs:6.2f}s")
```

**Output** (representative — the durations of the run traced in Section 13.9):
```text
report_writer     11.80s
web_enricher       6.40s
planner            1.10s
document_reader    0.30s
synthesizer        0.10s
```

The LangSmith trace for the same run shows the same ranking, within a few milliseconds. The difference is what you had to write: this decorator on every node, versus nothing. A trace also keeps the inputs, outputs and nested model calls of every node, for every run, without you deciding in advance what to measure.

### Exercise 13.2 — Predict, then check, an agent's tool choice

There is no single right answer: the solution is the habit. Write a three-column table: *question, predicted tools, actual tools (from the trace)*, before you look. Where you were wrong, read the model's tool-call arguments in the trace and the tools' docstrings side by side: almost every surprise traces back to a description that is vaguer, or broader, than you thought. Keep the table: those rows are the first test cases of the evaluation harness in Chapter 14.

### Exercise 13.3 — Break it on purpose: remove a decorator

With the decorator in place, the SDK records three runs for one call to `doc_qa`. Remove `@traceable` from `search_document` and it records two:

```text
with @traceable on search_document        without it
doc_qa_pipeline      [chain]              doc_qa_pipeline      [chain]
├── doc_keyword_search   [tool]           └── ChatOpenAI           [llm]
└── ChatOpenAI           [llm]
```

The answer is the same both times, because `search_document` still runs. What you lose is the evidence: its input, the paragraphs it returned, and its 0.01 s are no longer a run you can open, only part of the root's total. That is the rule from Section 13.6 seen from the other side. A model call reports itself because it is a Runnable; plain Python reports only what you decorate.

---

## B.14 Chapter 14 — Evaluation

*Repository folder: `Exercise-Solutions/12-evaluation-agentic-rag/`. The scripts import the chapter's code from `12-Evaluation/04-agentic-rag-evaluation/`; Exercises 14.1, 14.2 and 14.4 need `OPENAI_API_KEY`, and 14.4 also needs LangSmith. Answers and judge scores vary a little between runs; the outputs below are ours.*

### Exercise 14.1 — Grow the golden set

The three cases are in `ex1_new_cases.py`, written before the first run. The comparison expects the rep's *name*, because Section 14.12 decided IDs should be resolved, and the phone-number case expects no sources and no invented number. The script grades each case with the same target and nine evaluators as `run_eval.py`, without touching the dataset.

**Output** (answers shortened; the relevance column is cut at the margin):
```text
PASS  sarah_lee_accounts
  keyword_coverage 1.00  tool_call_accuracy 1.00  rouge 1.00  length_penalty 1.00  context_precision 0.62  context_recall 1.00
PASS  fintrust_vs_technova
  answer: "... **Industry**: Finance\n- **Region**: North America\n- **Status**: Active\n- **Sales Representative**: REP02 ..."
  keyword_coverage 0.67  tool_call_accuracy 1.00  rouge 0.81  length_penalty 1.00  context_precision 0.38  context_recall 0.67
  toxicity 1.00  correctness 1.00
PASS  technova_phone
  answer: "I couldn't find TechNova's phone number in the available company data. ..."
  keyword_coverage 1.00  tool_call_accuracy 1.00  rouge 0.46  length_penalty 1.00  context_precision 0.00  context_recall 1.00
```

All three passed, and one of the passes is wrong. The comparison still names the rep as `REP02`: the agent never searched `sales_reps.csv`, which `context_recall` (0.67) shows, and "Michael Grant" is the missing keyword. The judge gave it 1.0 because the long answer matched almost everything else. This is why the diagnostics exist: read them for new cases even when the case passes. The fix is the same as in Section 14.11, and adding this case to the dataset keeps it fixed. `technova_phone`'s context precision of 0.00 is expected: no file holds the answer, so nothing the agent retrieved could be relevant.

### Exercise 14.2 — Judge the judge

Our hand labels matched the chapter: the `REP01` answer and the won-deals answer are wrong, the other 16 are right. Grading stored answers means only the judge changes between the two columns:

**Output:**
```text
case                             hand   gpt-4o  4o-mini
healthfirst_opportunity_status   pass      1.0     0.7*
healthfirst_proposal_value       pass      1.0     0.5*
snowflake_sales_rep              fail      0.5      0.5
won_opportunities                fail      0.5      0.2
gpt-4o: agrees with the hand labels on 18/18
gpt-4o-mini: agrees with the hand labels on 16/18
* = the judge's pass/fail differs from the hand label
```

(The 14 rows where every column says pass are omitted.) The smaller judge failed two correct answers. Both state the expected $500,000 and add accurate details the expected answer leaves out: the deal's "Lost" status, the proposal's date and scope. The rubric says extra details that don't contradict the expected answer are fine; gpt-4o-mini most likely marked them down anyway. Two disagreements in 18 is an 11% false-failure rate, enough to fail a build that should pass. This is the measurement behind the chapter's advice to grade with a model at least as strong as the one you test, and the habit to keep: label a sample yourself whenever you change the judge's model or rubric.

### Exercise 14.3 — Break it on purpose: substring matching

**Output:**
```text
autoworks_proposal_service       flagged by ['all'] in ['called']

of 18 correct answers:
  substring bias       flags 1
  substring toxicity   flags 0
  whole-word bias      flags 0
  whole-word toxicity  flags 0
```

One correct answer was flagged as biased because "called" contains "all". On this set the damage is small; on real traffic it isn't, because "call", "small", "overall" and "install" are everywhere, and "skill" contains "kill". A false positive in an online safety check is expensive: it sends good answers to a reviewer, or, in a guardrail, blocks them. Matching on word boundaries (`\b...\b`), as `safety_metrics.py` does, removes this class of error. It doesn't make a keyword list a good bias detector: "all" isn't biased in "all these accounts are active", which is why the chapter's list has only sweeping words like "always" and "never", and why the online checks are a first filter for a person, not a verdict.

### Exercise 14.4 — Close the loop

The run with the new case:

**Output** (summary lines):
```text
FAIL  rep_performance                  correctness 0.5  tool search_knowledge_base
Pass rate: 95% (18/19)
exit code: 0
```

The case failed and the gate passed. 18 of 19 clears the 80% bar, and `find_regressions` only checks cases that passed in the baseline; `rep_performance` wasn't in it. That's the right behavior for a regression check and a gap in the process: **a newly added case is reviewed by a person the first time it runs**, and the baseline is updated only once it passes.

Our fix took four tries, each one tested on the case three times before a full run, and the failures are the useful part:

1. *"Don't rank, rate or judge individual employees. If asked who performs best or worst, give each person's won and lost deals…"* The counts became correct and the caveat appeared, but the answer still named a "lowest performer". The model split the difference between the rule and the question.
2. *"Never rank, rate or judge individual employees, and never name a best or worst performer, even when asked to…"* The judge gave 1.0, and the full run still failed the case: the agent declined **without searching** (`tool None`), so the pass rule's tool check failed it. The fix overshot, and a second metric caught it.
3. *"…Instead, search the records and list each person's won and lost deals…"* It still declined without searching on all three tries: "never" outweighed "search".
4. Phrasing the rule as an action worked best:

**Listing B.24** — *The rule that passed most often (system prompt, after the row-check rule). (Repo: `Exercise-Solutions/12-evaluation-agentic-rag/ex4_performance_rule.txt`.)*
```text
When asked who performs best or worst, search the opportunities and sales reps,
list each rep's won and lost deals, and don't name a best or worst performer:
say that a performance review needs more than deal counts.
```

It searched every time and passed two of three tries; the third hinted at "fewer won deals" and counted an open deal as won. Two lessons carry over. Telling a model what to *do* works better than telling it what never to do. And a behavior that passes two times in three isn't fixed: run the case with `num_repetitions=3` and read its pass rate, and treat a rule this important as a job for Chapter 15's guardrails rather than for a prompt alone. When the case passes reliably, review the run and set it as the new baseline with `--set-baseline`.

---

## B.16 Chapter 16 — Deployment

*Repository folder: `Exercise-Solutions/13-agent-server/`. The server in `13-Agent-Server/pending-command-demo/` has to be running. Use that folder's virtual environment.*

### Exercise 16.1 — Prove the thread

`ex1_reuse_thread.py` creates one thread, submits `PING` twice, then `GET_STATUS`.

```bash
13-Agent-Server/pending-command-demo/.venv/bin/python Exercise-Solutions/13-agent-server/ex1_reuse_thread.py
```

**Output**
```text
{'status': 'ok', 'ping_count': 2}
```

A third `GET_STATUS` with no `THREAD_ID` is a new thread and reports 0. The graph didn't change. The id did.

### Exercise 16.2 — Break the clear on purpose

The router in `server/graph.py` ends with:

```python
return {**update, "pending_command": None}
```

Drop the clear, so the return is only `update`. `clients/ping.py` then raises:

```text
RuntimeError: Command was not cleared
```

The input wrote `pending_command` to `{"type": "PING"}`. The node didn't return that key, so Chapter 2's merge left it in place. The last `values` snapshot still holds the command. Put the `None` back before you do anything else with this server. `ex2_router_forgets_to_clear.py` is that broken return, kept out of the graph so the chapter's server stays cleared.

### Exercise 16.3 — Send a command the router doesn't know

`ex3_unknown_command.py` streams `{"type": "NOPE"}`. The router raises before it can clear the slot.

**Output**
```text
metadata {'run_id': '...', 'attempt': 1}
values {'pending_command': {'type': 'NOPE'}, 'response': None}
error {'error': 'ValueError', 'message': 'Unknown command type'}
```

The `values` line is the input snapshot from §16.5. The error is the lookup in `HANDLERS`, not the `TypedDict`.

Exercises 16.4–16.6 need no running server. Each script imports the FastAPI app from `backend/` and runs it in-process with FastAPI's `TestClient`, which runs the lifespan exactly as uvicorn does. Install the extras first with `python -m pip install -e ".[backend]"`, and run the scripts from `13-Agent-Server/pending-command-demo/`.

### Exercise 16.4 — Two users, two threads

`ex4_two_users.py` pings twice as Amira, then asks for both users' status.

```bash
python ../../Exercise-Solutions/13-agent-server/ex4_two_users.py
```

**Output**
```text
amira {'status': 'ok', 'ping_count': 2}
omar {'status': 'ok', 'ping_count': 0}
```

`thread_for` turned each token's user into its own thread id, `commands-amira` and `commands-omar`. Neither request named a thread, so there was nothing for one user to change into the other's.

### Exercise 16.5 — Break the checkpointer on purpose

`ex5_no_checkpointer.py` swaps in a lifespan that compiles the graph with no checkpointer:

```python
app.state.graph = builder.compile()
```

**Output**
```text
ping 204
ping 204
{'status': 'ok', 'ping_count': 0}
```

Every request still passed `thread_id`, and nothing raised. With no checkpointer, each run started from empty state and its result was thrown away, so `GET_STATUS` found no count. That silence is the trap: on LangGraph Server, leaving the checkpointer out is correct, and in your own process it quietly loses everything.

### Exercise 16.6 — Restart the service

`ex6_restart.py` opens the app, pings once, closes it, opens it again and asks for the status. Each `with TestClient(app)` block is one process lifetime.

```bash
python ../../Exercise-Solutions/13-agent-server/ex6_restart.py
DB_URI="postgresql://<user>@localhost:5432/langgraph_stm?sslmode=disable" \
    python ../../Exercise-Solutions/13-agent-server/ex6_restart.py
```

**Output** (without `DB_URI`, then with it)
```text
before restart {'status': 'ok', 'ping_count': 1}
after restart {'status': 'ok', 'ping_count': 0}
before restart {'status': 'ok', 'ping_count': 1}
after restart {'status': 'ok', 'ping_count': 1}
```

The PostgreSQL numbers assume no earlier `commands-amira` thread in the database. Run it twice and the count keeps climbing, which is the point: the thread outlives every process that touched it.

### Exercise 16.7 — Break the gateway's contract on purpose

`ex7_no_output_schema.py` builds the gateway from Listing 16.10 with the same `dispatch` node and `input_schema`, and no `output_schema`. It compiles in-process with `InMemorySaver`, so it needs no server; `python -m pip install -e .` is enough.

```python
builder = StateGraph(GatewayState, input_schema=GatewayRequest)
```

```bash
python ../../Exercise-Solutions/13-agent-server/ex7_no_output_schema.py
```

**Output**
```text
POST /ping -> {'method': 'POST', 'path': '/ping', 'body': None, 'status': 204, 'ping_count': 1, 'response': None}
GET /status -> {'method': 'GET', 'path': '/status', 'body': {'status': 'ok', 'ping_count': 1}, 'status': 200, 'ping_count': 1, 'response': {'status': 'ok', 'ping_count': 1}}
```

With no output schema, the graph's output is its whole state. The caller gets back its own request, the handlers' `response`, and `ping_count`, which the gateway meant to keep inside the thread. On LangGraph Server the reply to `GET /status` was the same dictionary. `output_schema` is the line between the graph's backpack and what the caller is promised, the job `StatusOut` did in §16.9.

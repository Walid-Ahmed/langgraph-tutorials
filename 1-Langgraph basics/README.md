# 1. LangGraph Basics — Your First Graph

**Book mapping:** Chapter 1 (Listing 1.1) and Chapter 2 — Your First Graph. Exercise solutions: [`Exercise-Solutions/1-basics/`](../Exercise-Solutions/1-basics/).

**Example files:**
- [`hello_langgraph.py`](hello_langgraph.py): Chapter 1's first graph. One node, `classify`, labels an email.
- [`00_simple_graph.py`](00_simple_graph.py): the same graph as Chapter 2 explains it, run on two emails, with a picture of the graph.
- [`01_two_node_graph.py`](01_two_node_graph.py): two nodes and a handoff, converting Celsius to Fahrenheit.

None of these needs a model, an API key or the network. Every later tutorial in this repo — reducers, routing, agents, checkpointing — is this same shape with more parts attached.

## The Concept: Graphs as Programs

LangGraph models a program as a *graph*: functions (**nodes**) connected by **edges**, all reading from and writing to a shared **state**. You declare the wiring once and let the framework drive execution, which keeps *what each step does* (node functions) apart from *how steps connect* (edges).

**Intuition:** a relay race. The state is the baton. Each node is a runner: it takes the baton, runs its leg, and hands it on. The edges are the track, laid out before the race starts.

## One node: `hello_langgraph.py` and `00_simple_graph.py`

```mermaid
flowchart LR
    START([START]) --> C["classify"]
    C --> END([END])
```

```python
class State(TypedDict):
    email: str      # what comes in
    kind: str       # the label classify adds


def classify(state: State) -> dict:
    kind = "meeting" if "lunch" in state["email"].lower() else "other"
    return {"kind": kind}           # only the field this node changed


graph = StateGraph(State)
graph.add_node("classify", classify)
graph.add_edge(START, "classify")
graph.add_edge("classify", END)
app = graph.compile()
```

- **The schema is the contract.** Every node receives these fields and may only update these fields.
- **A node returns a partial update.** `classify` returns only `kind`; LangGraph merges it into the state, and `email` passes through untouched.
- **Names and functions are separate.** Edges refer to the string `"classify"`, so you can insert steps before or after it without touching its code.
- **`compile()` checks the wiring** and returns a runnable app; `invoke()` returns the final state as a plain dict.

```bash
python "1-Langgraph basics/hello_langgraph.py"
python "1-Langgraph basics/00_simple_graph.py"
```

Expected output of `00_simple_graph.py` (after the Mermaid text that `plot_graph` prints):

```python
{'email': 'Lunch Tue?', 'kind': 'meeting'}
{'email': 'Your parcel has shipped', 'kind': 'other'}
```

Same wiring, different data: that separation is the whole point.

## Two runners: `01_two_node_graph.py`

Converts Celsius to Fahrenheit (°F = °C × 9/5 + 32) in two steps.

```mermaid
flowchart LR
    START([START]) --> S["scale (× 9/5)"]
    S --> H["shift (+ 32)"]
    H --> END([END])
```

| Stage | Reads | Writes |
|---|---|---|
| `scale` | `celsius` | `scaled` |
| `shift` | `scaled` | `fahrenheit` |

```bash
python "1-Langgraph basics/01_two_node_graph.py"
```

```python
{'celsius': 25, 'scaled': 45.0, 'fahrenheit': 77.0}
{'celsius': 100, 'scaled': 180.0, 'fahrenheit': 212.0}
```

The edge `scale → shift` is the handoff: `shift` never calls `scale`, it reads `scaled` from the baton.

## Exercises

Chapter 1's exercises need only a pencil; their solutions are in the book's Appendix B. These are Chapter 2's:

1. **Finish Figure 1.4.** Add a `draft` node after `classify` that writes a `reply`.
2. **Track visited nodes.** In the Celsius graph, add `visited: list` and have each node append its name. Without a reducer the list is replaced (tutorial 2 shows the fix).
3. **Validate the input.** Before a one-node Celsius converter, reject temperatures below absolute zero with a conditional edge.

Solutions live in [`Exercise-Solutions/1-basics/`](../Exercise-Solutions/1-basics/).

## Next Step

[Tutorial 2 — Reducers](../2-Reducer/README.md): what "merging a state update" actually means, and how to control it when the default (overwrite) is wrong.

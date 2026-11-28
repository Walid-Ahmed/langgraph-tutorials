# 5. Dynamic Interrupt: `interrupt()` Inside a Node

`interrupt_before` (see `05-run-until-interrupt/`) pauses *between* nodes and is
set when you compile. `interrupt()` pauses *inside* a node, at the line where
it's called, and hands a payload to the caller:

```python
decision = interrupt({"question": "Approve this draft?", "draft": state["draft"]})
```

The caller resumes with `Command(resume=...)`, and that value becomes the
return value of `interrupt()`:

```python
graph.invoke(Command(resume={"approved": True}), config)
```

Two rules:

- `interrupt()` needs a checkpointer and a `thread_id`, like every pause.
- On resume the paused node runs again from its first line. Keep code before
  `interrupt()` free of side effects (the demo prints `human_review started`
  on every pass so you can see it).

Run it from the repository root (no API key needed):

```bash
python "7-Checkpointing/05-dynamic-interrupt/00_interrupt_inside_node.py"
```

This is Chapter 9's "Pausing from inside a node" section.

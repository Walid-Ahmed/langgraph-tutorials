# A small shop on LangGraph Server

Companion code for Chapter 16 of *Building AI Agents with LangGraph*.

One graph, `shop`, serves a tiny store with three products. Each shopper has one thread, and three kinds of call reach the shop:

- **A command** from a cart button: `ADD_ITEM`, `REMOVE_ITEM` or `CHECKOUT`, written into the thread's `pending_command` slot. One node calls the matching handler and clears the slot. No model and no API key.
- **A chat message** to the shop's assistant ("add two of the blue mugs"). A small agent answers and changes the cart through the same handlers, as tools. This part needs `OPENAI_API_KEY`.
- **An endpoint** for things no thread owns: `GET /api/products` in the FastAPI service lists the shelf.

`pending_command` is ordinary state. It is not `langgraph.types.Command`.

Python 3.12 is the tested interpreter (the project allows 3.11–3.13). From this folder:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
langgraph dev --no-browser
```

For the chat, start the server in a terminal where `OPENAI_API_KEY` is set (`export OPENAI_API_KEY=...`, or load the repository's `.env`). The commands work without it.

Leave that process running. In a second terminal, from this same folder, activate `.venv` and press the cart buttons from the command line:

```bash
python clients/cart.py ADD_ITEM mug-blue 2
export THREAD_ID="paste-the-printed-id"
python clients/cart.py ADD_ITEM tote-bag
python clients/cart.py CHECKOUT
```

They print `{"items": {"mug-blue": 2}, "total": 24}`, then `{"items": {"mug-blue": 2, "tote-bag": 1}, "total": 42}`, then the order: `{"status": "placed", "items": {"mug-blue": 2, "tote-bag": 1}, "total": 42}`. Without `THREAD_ID`, each run starts a new, empty cart.

Then talk to the assistant on a thread (this calls the model):

```bash
unset THREAD_ID
python clients/chat.py "add two of the blue mugs"
```

The reply streams in as the model writes it, followed by `cart: {"mug-blue": 2}`. The wording varies from run to run.

`SERVER_URL` defaults to `http://127.0.0.1:2024`. If that port is taken, start with `langgraph dev --no-browser --port 2025` and set `SERVER_URL=http://127.0.0.1:2025` in the client terminal. Stop the server with Ctrl+C.

## Option B: the same graph behind your own FastAPI service

`backend/` runs the graph inside a FastAPI process instead of on LangGraph Server. It reuses the `builder` from `server/graph.py` and compiles it with a checkpointer the service owns. The browser (here, `curl`) sends a demo bearer token, never a thread id. The service picks one thread per user.

From this folder:

```bash
python -m pip install -e ".[backend]"
uvicorn backend.app:app --port 8000
```

In a second terminal:

```bash
curl localhost:8000/api/products
curl -X POST localhost:8000/api/cart/items -H "Authorization: Bearer token-amira" \
     -H "Content-Type: application/json" -d '{"product_id": "mug-blue", "quantity": 2}'
curl -X POST localhost:8000/api/checkout -H "Authorization: Bearer token-amira"
curl -X POST localhost:8000/api/checkout -H "Authorization: Bearer token-omar"
```

To talk to the assistant through the backend, start uvicorn in a terminal where `OPENAI_API_KEY` is set and send the shopper's message:

```bash
curl -X POST localhost:8000/api/chat -H "Authorization: Bearer token-amira" \
     -H "Content-Type: application/json" -d '{"message": "add two of the blue mugs"}'
```

It answers the assistant's sentence and the cart read from state, for example `{"reply":"I added two blue mugs to your cart.","cart":{"items":{"mug-blue":2},"total":24}}`.

The products answer with no token at all: the shelf belongs to nobody's thread. Amira's add answers `{"items":{"mug-blue":2},"total":24}` and her checkout `{"items":{"mug-blue":2},"total":24,"status":"placed"}`. Omar's cart is a different thread, so his checkout answers 409 `{"detail":"Cart is empty"}`. A cart URL with no token answers 401 `{"detail":"Not authenticated"}`, and an unknown one 401 `{"detail":"Unknown token"}`.

Without `DB_URI`, threads live in memory and a restart empties every cart. To keep them, point `DB_URI` at the database from Appendix F before starting uvicorn:

```bash
export DB_URI="postgresql://<user>@localhost:5432/langgraph_stm?sslmode=disable"
```

The startup log says which checkpointer is in use (`Checkpointer: PostgreSQL` or `Checkpointer: memory`).

## Every way an endpoint reaches a graph: a small planner

`planner/` is a second FastAPI service with its own graph. A user types what they want planned, the agent drafts the steps, the user approves, and later presses **Run plan**. Each URL reaches the graph in a different way:

| URL | How it reaches the graph | Model call? |
|---|---|---|
| `GET /api/plan` | Not at all: reads the saved state, no node runs | No |
| `POST /api/plans` | From the beginning: free text in `messages`, the agent drafts, the run pauses for approval | Yes |
| `POST /api/plans/approve` | From where it paused: `Command(resume=...)` | No |
| `POST /api/plans/run` | Part way through: a `RUN_PLAN` command enters at `run_plan` | Only for `{suggest: ...}` |

When the plan runs, plain code fills the placeholder whose value is known (`{owner}`, the user's name), and the model is asked only for the ones that need judgement (`{suggest: ...}`).

In a terminal where `OPENAI_API_KEY` is set:

```bash
uvicorn planner.app:app --port 8001
```

In a second terminal:

```bash
curl -X POST localhost:8001/api/plans/run -H "Authorization: Bearer token-amira"
curl -X POST localhost:8001/api/plans -H "Authorization: Bearer token-amira" \
     -H "Content-Type: application/json" -d '{"request": "plan my mom'"'"'s birthday dinner on Saturday"}'
curl -X POST localhost:8001/api/plans/approve -H "Authorization: Bearer token-amira" \
     -H "Content-Type: application/json" -d '{"approve": true}'
curl -X POST localhost:8001/api/plans/run -H "Authorization: Bearer token-amira"
curl localhost:8001/api/plan -H "Authorization: Bearer token-amira"
```

The first run answers 409 (`No saved plan to run`). The draft comes back with placeholders and `"status": "waiting for approval"`, the approval answers `"saved"`, and the run answers a to-do list with the name filled in and each suggestion chosen by the model. The wording varies from run to run.

## Talk to the shop's data: a reports agent

`reports/` answers a shop owner's questions ("How much revenue did we make each month?") from a small SQLite sales database built from the same three products. The model writes one SQL query. Plain code reads the schema, rejects anything that isn't a single read-only `SELECT`, plans the query with `EXPLAIN` so a made-up column fails before it runs, pauses for a person to approve the query, runs it on a read-only connection, and draws a bar chart when the result is a label and a number per row. A rejected or failing query goes back to the model with the error, up to three tries.

```bash
python -m pip install -e ".[reports]"
python -m reports.check_demo        # the guard on four bad queries, no API key
export OPENAI_API_KEY=...
python -m reports.ask "How much revenue did we make each month?"
python -m reports.ask "Who are our top three customers by revenue, and how many orders did each place?"
```

The database ships in the repo as `reports/shop.db`: 6 customers, the 3 products, and 90 orders from July to November 2026 (8 of them refunded). Open it with `sqlite3 reports/shop.db` to look around. `python -m reports.shop_db` rebuilds it with the same orders, and `reports/graph.py` rebuilds it if the file is missing. Answer `y` to run the query. The monthly question prints five rows, July to November 2026 (648, 474, 642, 654, 552), and saves `chart.png` in the folder you ran from. The SQL's wording varies from run to run; the numbers come from the database.

## Going to production

See [PRODUCTION.md](PRODUCTION.md) for `langgraph up`, `build` and `deploy`, the `langgraph.json` keys that matter with real users, and what the FastAPI service needs in production (Chapter 16, §16.13).

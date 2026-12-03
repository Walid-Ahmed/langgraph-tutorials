# From a laptop to a production host

Companion notes for Chapter 16 of *Building AI Agents with LangGraph*, §16.13. The chapter keeps a short version; this page has the full notes, with the commands and settings we tried against this folder's shop. Section numbers (§16.x) and exercise numbers refer to the book.

Both halves of Chapter 16 ran on one laptop. `langgraph dev` keeps threads in memory, and uvicorn on port 8000 is a single process. Production changes where the graph runs and who can reach it, not what the graph does.

**LangGraph Server (option A).** The CLI that started `langgraph dev` also has the production steps. `langgraph up` runs the server in Docker, with PostgreSQL (for the threads) and Redis (for passing runs and streams between the server's processes) beside it, on port 8123 by default. It starts its own database unless you pass `--postgres-uri`. It needs `LANGSMITH_API_KEY` for local use and a license key, `LANGGRAPH_CLOUD_LICENSE_KEY`, for production. `langgraph build -t <image>` produces a Docker image you can run on any container host, and `langgraph dockerfile` writes the Dockerfile instead if you'd rather edit it. `langgraph deploy`, a beta command in the CLI version we pinned, sends the image to **LangSmith Deployment**, the hosted option, where LangChain runs the server for you.

We ran `langgraph up` against this chapter's shop. A cart command and a chat turn gave the same answers on port 8123 as they did under `langgraph dev`, and this time the threads were in PostgreSQL. One thing caught us out: the server runs in a container, so a key exported in your shell doesn't reach it. That goes for `LANGSMITH_API_KEY`, without which the server stops at start-up with `License verification failed`, and for the assistant's `OPENAI_API_KEY`. Put both keys in a `.env` file and point the `env` key of `langgraph.json` at it (`"env": ".env"`), and keep that file out of Git.

Two keys in `langgraph.json` matter once real users arrive. `auth` points at an `Auth` handler from `langgraph_sdk`, so the server checks every request. That's the login check option A needs on a public page. `http.app` mounts your own FastAPI app next to the server's routes, a middle path where the server keeps the threads and you add the URLs it doesn't have. One more server setting is worth knowing: when a second run arrives on a busy thread, the run's `multitask_strategy` (`reject`, `interrupt`, `rollback` or `enqueue`) decides what happens, which is §16.6's one-slot rule handled for you.

**Your FastAPI service (option B).** It's an ordinary Python web app, so it ships like one: a container, a process manager, environment variables. Appendix E covers the FastAPI side. The parts that are specific to a graph:

| Concern | What to do |
|---|---|
| Threads | Always set `DB_URI`. `InMemorySaver` loses every thread on a restart (Exercise 16.6). |
| Database connections | One connection per process is fine for the demo. Under load, pass `AsyncPostgresSaver` a connection pool (`psycopg_pool.AsyncConnectionPool`) instead. |
| More than one worker | Each uvicorn worker compiles its own graph. They share threads only through PostgreSQL, never through memory. |
| Secrets | `DB_URI` and any model keys come from the environment or a secret manager, never from code. |
| Login | Replace `DEMO_TOKENS` with your real session or token check. |
| Two clicks at once | One slot per thread means two overlapping requests for one user race. Reject or queue the second, for example with a lock per thread. |

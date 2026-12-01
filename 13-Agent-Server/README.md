# 13 — Agent Server

Serving a graph with LangGraph Server and with your own FastAPI service (book Chapter 16).

| Folder | What it shows |
|---|---|
| [`pending-command-demo/`](pending-command-demo/) | A tiny shop: cart commands (`ADD_ITEM`, `REMOVE_ITEM`, `CHECKOUT`) on a shopper's thread, a shopping assistant that uses the same handlers as tools, and a FastAPI service with a stateless products endpoint. Commands need no API key; the chat needs `OPENAI_API_KEY`. |

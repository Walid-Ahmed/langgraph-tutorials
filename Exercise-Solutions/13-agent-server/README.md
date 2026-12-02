# Exercise solutions for Chapter 16

The server in `13-Agent-Server/pending-command-demo/` has to be running (`langgraph dev --no-browser` from that folder). Use that folder's virtual environment for the client scripts. Exercise 16.7 also needs the server started with `OPENAI_API_KEY` set.

Exercises 16.4–16.6 and 16.8 need no running server. Exercise 16.8 uses the reports agent's database (`python -m pip install -e ".[reports]"`). Exercises 16.4–16.6 import the FastAPI app from `backend/` (install it with `python -m pip install -e ".[backend]"`) and run it in-process with FastAPI's `TestClient`, from `13-Agent-Server/pending-command-demo/`.

| Exercise | File | What it shows |
|---|---|---|
| 16.1 | `ex1_reuse_thread.py` | Two adds on one thread make two mugs; a new thread starts with an empty cart |
| 16.2 | `ex2_router_forgets_to_clear.py` | The return line with the clear removed, and the error that produces |
| 16.3 | `ex3_unknown_command.py` | A command type the router does not know (`APPLY_COUPON`) |
| 16.4 | `ex4_two_users.py` | Two users on the FastAPI service get separate carts |
| 16.5 | `ex5_no_checkpointer.py` | The FastAPI graph compiled with no checkpointer: the cart forgets the first mug |
| 16.6 | `ex6_restart.py` | A restart loses the cart in memory and keeps it in PostgreSQL |
| 16.7 | `ex7_assistant_checkout.py` | Asking the assistant to pay: it has no checkout tool, so the cart is unchanged |
| 16.8 | `ex8_no_read_only.py` | The sales database opened without `mode=ro`: one `DELETE` empties the orders table (on a copy) |

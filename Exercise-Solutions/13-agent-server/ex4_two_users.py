# Exercise 16.4 — two users, two carts, one FastAPI service.
#
# Amira adds two blue mugs, Omar adds a tote bag. The service picks each
# user's thread from the token, so the carts never mix.
#
# Why this matters:
# - The browser never names a thread, so it can't read or change someone else's cart.
# - The graph is unchanged. Only the thread_id the backend passes differs.
#
# Before you run this:
#    python -m pip install -e ".[backend]"
#    from 13-Agent-Server/pending-command-demo/
#
# Run it with (from 13-Agent-Server/pending-command-demo/, DB_URI unset):
#    python ../../Exercise-Solutions/13-agent-server/ex4_two_users.py
#
# Expected:
#    amira {'items': {'mug-blue': 2}, 'total': 24}
#    omar {'items': {'tote-bag': 1}, 'total': 18}

from fastapi.testclient import TestClient

from backend.app import app

AMIRA = {"Authorization": "Bearer token-amira"}
OMAR = {"Authorization": "Bearer token-omar"}
two_mugs = {"product_id": "mug-blue", "quantity": 2}
one_tote = {"product_id": "tote-bag"}

# TestClient runs the lifespan, so the graph is compiled exactly as under uvicorn.
with TestClient(app) as client:
    print("amira", client.post("/api/cart/items", json=two_mugs, headers=AMIRA).json())
    print("omar", client.post("/api/cart/items", json=one_tote, headers=OMAR).json())

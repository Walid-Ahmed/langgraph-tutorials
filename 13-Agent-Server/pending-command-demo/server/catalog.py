# The shelf for Chapter 16's shop: three products, the same for every shopper.
#
# Three places read it: the handlers (to price a cart and reject unknown
# products), the assistant's prompt (so the model knows what it can add), and
# the FastAPI endpoint GET /api/products (the stateless half of the shop).
#
# Why this matters:
# - The catalog is not state. No thread owns it, so showing it needs no
#   command and no graph run: it is a plain read, the job of an endpoint.
#
# It is not run on its own. Run the shop with (from
# 13-Agent-Server/pending-command-demo/):
#    langgraph dev --no-browser

# product_id -> name and price in whole dollars, so totals print without rounding.
PRODUCTS = {
    "mug-blue": {"name": "Blue mug", "price": 12},
    "mug-red": {"name": "Red mug", "price": 12},
    "tote-bag": {"name": "Tote bag", "price": 18},
}

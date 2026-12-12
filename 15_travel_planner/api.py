"""ASGI entry point: `uvicorn api:app --reload`.

The app itself lives in travel_planner/api.py.
"""

from travel_planner.api import app

__all__ = ["app"]

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)

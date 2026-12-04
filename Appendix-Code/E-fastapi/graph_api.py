# graph_api.py: a LangGraph graph behind FastAPI, with a streaming endpoint (Appendix E, Listing E.3).
# Chapter 2's two-node Celsius-to-Fahrenheit graph is compiled once when the
# app starts. POST /convert returns the final state; POST /convert/stream sends
# each node's update as soon as that node finishes.
# No API key needed. Prerequisite: pip install -r "Appendix-Code/E-fastapi/requirements.txt"
# Run from the repository root:
#   uvicorn graph_api:app --app-dir "Appendix-Code/E-fastapi" --reload
# Then try:
#   curl -X POST http://127.0.0.1:8000/convert -H "Content-Type: application/json" -d '{"celsius": 25}'
#   curl -N -X POST http://127.0.0.1:8000/convert/stream -H "Content-Type: application/json" -d '{"celsius": 25}'

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langgraph.graph import END, START, StateGraph


class TempState(TypedDict):
    celsius: float
    scaled: float
    fahrenheit: float


def scale(state: TempState) -> dict:
    return {"scaled": state["celsius"] * 9 / 5}


def shift(state: TempState) -> dict:
    return {"fahrenheit": state["scaled"] + 32}


def build_graph():
    builder = StateGraph(TempState)
    builder.add_node("scale", scale)
    builder.add_node("shift", shift)
    builder.add_edge(START, "scale")
    builder.add_edge("scale", "shift")
    builder.add_edge("shift", END)
    return builder.compile()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup: compile the graph and keep it on app.state.
    # Chapter 16 opens a PostgreSQL checkpointer here in the same way.
    app.state.graph = build_graph()
    yield
    # Code after yield runs once at shutdown (close pools, files, and so on).


class ConvertIn(BaseModel):
    celsius: float = Field(ge=-273.15)


class ConvertOut(BaseModel):
    celsius: float
    fahrenheit: float


app = FastAPI(title="Graph API", lifespan=lifespan)

# Lets a web page served from another address (here a local dev server) call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/convert", response_model=ConvertOut)
async def convert(body: ConvertIn, request: Request):
    graph = request.app.state.graph
    initial_state = {"celsius": body.celsius}
    result = await graph.ainvoke(initial_state)  # async version of invoke
    return result  # response_model keeps celsius and fahrenheit, drops scaled


@app.post("/convert/stream")
async def convert_stream(body: ConvertIn, request: Request):
    graph = request.app.state.graph
    initial_state = {"celsius": body.celsius}

    async def node_updates():
        # stream_mode="updates" yields {node_name: what_it_returned} after each node.
        async for update in graph.astream(initial_state, stream_mode="updates"):
            yield json.dumps(update) + "\n"  # one JSON object per line

    return StreamingResponse(node_updates(), media_type="application/x-ndjson")

# Appendix E — FastAPI Cheat-Sheet


Everything up to Chapter 15 runs a graph from a script: you type `python`, the graph runs, the output prints. Chapter 16 changes who calls the graph. The caller becomes a browser, a phone app or another service, and the request arrives over HTTP. Chapter 16 uses **FastAPI**, a popular Python web framework, to receive those requests, and it explains the FastAPI parts it needs as it goes. This appendix is the longer version, for readers who haven't built a web API before or want a reference beside the chapter.

You'll build three small services, each one adding a layer. The first answers a URL with JSON (§E.2). The second checks the JSON it receives, answers errors with the right status code, splits its URLs into a router and asks for a login token (§E.3). The third puts Chapter 2's Celsius-to-Fahrenheit graph behind an endpoint and streams each node's result as it finishes (§E.4). After that comes a short tour of how to serve an AI model (§E.5) and a one-page cheat-sheet with the errors you'll meet most (§E.6). None of the three services needs an API key.

The examples are trimmed from, and in the spirit of, the author's FastAPI tutorial repository, github.com/Walid-Ahmed/fastapi-ai-apis, which goes further into HTML pages, forms, a database and serving models.

---

## E.1 HTTP in five words

A web API is a program that waits for **requests** and sends back **responses**. Five words cover almost everything the book does with one:

| Word | What it is | Example |
|---|---|---|
| **Method** | The kind of request. `GET` reads, `POST` creates or runs something, `PUT`/`PATCH` change, `DELETE` removes | `GET` |
| **Path** | Which thing you're asking about | `/weather/cairo` |
| **Query string** | Optional settings after `?` | `?decimals=0` |
| **Body** | Data sent with the request, usually JSON. `GET` requests don't have one | `{"city": "Oslo", "celsius": -3}` |
| **Status code** | A number on the response that says how it went | `200` OK, `404` not found |

FastAPI's job is to match a method and a path to one of your Python functions, turn the path, query string and body into ordinary function arguments, run the function, and turn what it returns into a JSON response. Install it, and **uvicorn**, the server that runs it, from the repository root:

```bash
pip install -r "Appendix-Code/E-fastapi/requirements.txt"
```

That installs `fastapi==0.162.0` and `uvicorn[standard]==0.54.0`, the versions Chapter 16 uses.

---

## E.2 A first app: endpoints and parameters

The smallest useful FastAPI app has two endpoints. An **endpoint** is one method and path, such as `GET /hello`, together with the function that answers it.

**Listing E.1** — *The smallest useful FastAPI app. (Repo: `Appendix-Code/E-fastapi/hello_api.py`.)*
```python
# hello_api.py: the smallest useful FastAPI app (Appendix E, Listing E.1).
# Two GET endpoints: one with a query parameter, one with a path parameter.
# Prerequisite: pip install -r "Appendix-Code/E-fastapi/requirements.txt"
# Run from the repository root:
#   uvicorn hello_api:app --app-dir "Appendix-Code/E-fastapi" --reload
# Then open http://127.0.0.1:8000/docs, or try:
#   curl "http://127.0.0.1:8000/hello?name=Amira"
#   curl "http://127.0.0.1:8000/convert/25"

from fastapi import FastAPI

app = FastAPI(title="Hello API")


@app.get("/hello")
def hello(name: str = "reader"):
    # name is not in the URL path, so FastAPI reads it from the query string: ?name=Amira
    return {"message": f"Hello, {name}!"}


@app.get("/convert/{celsius}")
def convert(celsius: float, decimals: int = 1):
    # celsius is in the path, so it comes from the URL; decimals is a query parameter.
    # FastAPI turns the text "25" into the float 25.0 because of the type hint.
    fahrenheit = round(celsius * 9 / 5 + 32, decimals)
    return {"celsius": celsius, "fahrenheit": fahrenheit}
```

Start it from the repository root:

```bash
uvicorn hello_api:app --app-dir "Appendix-Code/E-fastapi" --reload
```

`hello_api:app` means "the variable `app` in the module `hello_api`", `--app-dir` tells uvicorn which folder that module is in, and `--reload` restarts the server whenever you save the file, which is handy while you're editing. The terminal now stays busy serving requests (Ctrl+C stops it). Open a second terminal and call it with `curl`, a command-line tool that sends one request and prints the response:

```bash
curl "http://127.0.0.1:8000/hello?name=Amira"
curl "http://127.0.0.1:8000/hello"
curl "http://127.0.0.1:8000/convert/25"
curl "http://127.0.0.1:8000/convert/36.6?decimals=0"
curl "http://127.0.0.1:8000/convert/warm"
```

**Output** (one line per request, status code in brackets):
```text
{"message":"Hello, Amira!"}                                    [200]
{"message":"Hello, reader!"}                                   [200]
{"celsius":25.0,"fahrenheit":77.0}                             [200]
{"celsius":36.6,"fahrenheit":98.0}                             [200]
{"detail":[{"type":"float_parsing","loc":["path","celsius"],"msg":"Input should be a valid number, unable to parse string as a number","input":"warm"}]}   [422]
```

Each line of the listing does a specific job:

- **`@app.get("/hello")`** is a decorator that registers the function below it as the answer to `GET /hello`. There's one for each method: `@app.post`, `@app.put`, `@app.delete`.
- **Where an argument comes from** depends on its name. `celsius` appears in the path pattern `"/convert/{celsius}"`, so it's a **path parameter**, read from the URL itself. `name` and `decimals` don't appear in the path, so they're **query parameters**, read from the part after `?`. A default value (`name: str = "reader"`) makes a query parameter optional.
- **The type hint is a rule.** `celsius: float` makes FastAPI convert the text `"25"` in the URL into the float `25.0`, and answer `422 Unprocessable Content` when it can't, as with `warm`. Your function never sees the bad value. That check is Pydantic at work, the same library as Appendix D.
- **Returning a dict** sends it as JSON with status `200`.

FastAPI also writes the documentation for you. With the server running, open http://127.0.0.1:8000/docs in a browser: every endpoint is listed with its parameters, and **Try it out** sends real requests. It's the quickest way to test an endpoint without `curl`.

---

## E.3 Request bodies, responses, errors and logins

A real service does more than read URLs. It receives JSON, decides what to send back, says clearly when something is wrong, and checks who is calling. Chapter 16's shop backend does all four, and Listing E.2 does the same in a smaller setting.

**Example: a city weather service.** Anyone may read the latest temperature for a city, but only a signed-in user may record a new one. A dict stands in for the database, so the example needs nothing else.

**Listing E.2** — *Request and response models, errors, a router and a login dependency. (Repo: `Appendix-Code/E-fastapi/weather_api.py`.)*
```python
# weather_api.py: request and response models, errors, a router and a dependency (Appendix E, Listing E.2).
# A tiny city-weather service. POST checks its JSON body with a Pydantic model,
# GET answers 404 for an unknown city, and writing needs a bearer token.
# Prerequisite: pip install -r "Appendix-Code/E-fastapi/requirements.txt"
# Run from the repository root:
#   uvicorn weather_api:app --app-dir "Appendix-Code/E-fastapi" --reload
# The curl commands in Appendix E (section E.3) call every endpoint.

from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

# A dict stands in for a database so the example needs nothing else.
READINGS = {"cairo": 31.0, "paris": 12.5}

# Demo token only. A real service checks a token issued by its login system.
DEMO_TOKENS = {"token-amira": "amira"}
bearer = HTTPBearer()


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> str:
    """Turn the Authorization header into a user name, or stop the request with 401."""
    user = DEMO_TOKENS.get(credentials.credentials)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown token")
    return user


class ReadingIn(BaseModel):
    """What a client sends to record a temperature."""

    city: str = Field(min_length=1, max_length=40)
    celsius: float = Field(ge=-90, le=60)  # the range ever measured on Earth


class ReadingOut(BaseModel):
    """What the client gets back. Only these fields, whatever the handler returns."""

    city: str
    celsius: float
    fahrenheit: float


def to_reading_out(city: str, celsius: float) -> ReadingOut:
    return ReadingOut(city=city, celsius=celsius, fahrenheit=round(celsius * 9 / 5 + 32, 1))


weather_router = APIRouter(prefix="/weather", tags=["weather"])


@weather_router.get("/{city}", response_model=ReadingOut)
def read_city(city: str):
    key = city.lower()
    if key not in READINGS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No reading for {city}")
    return to_reading_out(key, READINGS[key])


@weather_router.post("", response_model=ReadingOut, status_code=status.HTTP_201_CREATED)
def record_reading(reading: ReadingIn, user: str = Depends(current_user)):
    # reading is a checked ReadingIn: a bad body never reaches this line (FastAPI answers 422).
    # user comes from current_user above, which ran first.
    READINGS[reading.city.lower()] = reading.celsius
    return to_reading_out(reading.city.lower(), reading.celsius)


app = FastAPI(title="Weather API")
app.include_router(weather_router)  # serves /weather/{city} and /weather
```

```bash
uvicorn weather_api:app --app-dir "Appendix-Code/E-fastapi" --reload
```

Then, in a second terminal, try each kind of request. The two `-H` options add **headers**, extra lines sent with the request: one says the body is JSON, and one carries the login token.

```bash
curl http://127.0.0.1:8000/weather/Cairo
curl http://127.0.0.1:8000/weather/Oslo
curl -X POST http://127.0.0.1:8000/weather -H "Content-Type: application/json" -d '{"city": "Oslo", "celsius": -3}'
curl -X POST http://127.0.0.1:8000/weather -H "Authorization: Bearer token-amira" -H "Content-Type: application/json" -d '{"city": "Oslo", "celsius": -3}'
curl -X POST http://127.0.0.1:8000/weather -H "Authorization: Bearer token-amira" -H "Content-Type: application/json" -d '{"city": "Oslo", "celsius": 300}'
curl http://127.0.0.1:8000/weather/oslo
```

**Output**
```text
{"city":"cairo","celsius":31.0,"fahrenheit":87.8}                       [200]
{"detail":"No reading for Oslo"}                                        [404]
{"detail":"Not authenticated"}                                          [401]
{"city":"oslo","celsius":-3.0,"fahrenheit":26.6}                        [201]
{"detail":[{"type":"less_than_equal","loc":["body","celsius"],"msg":"Input should be less than or equal to 60","input":300,"ctx":{"le":60.0}}]}   [422]
{"city":"oslo","celsius":-3.0,"fahrenheit":26.6}                        [200]
```

Six requests, six different paths through the code. Figure E.1 shows the order in which FastAPI handles each request, and where each error comes from.

![A POST request passes five steps in order: match the route, run dependencies such as current_user, validate the body against ReadingIn, run your function record_reading, and shape the reply with response_model. Steps one to four each have an exit: 404 unknown path, 401 bad token, 422 bad input, and your own HTTPException. The last step answers 201 with JSON.](figures/appendix-e/fig-e-1-request-path.png)

**Figure E.1** — *One request through Listing E.2. The first failing step answers, so a request with a bad token gets `401` even if its body is also wrong.*

Here's what each part of the listing contributed.

**Request body.** `record_reading` has a parameter `reading: ReadingIn`, and `ReadingIn` is a Pydantic model. Because the type is a model, FastAPI reads that argument from the JSON **body**, validates it with the model's rules, and passes a `ReadingIn` object. The fifth request sent `300` degrees, beyond the `le=60` rule, so FastAPI answered `422` and `record_reading` never ran. The `"loc"` value `["body", "celsius"]` says exactly where the problem was.

**Response model.** `response_model=ReadingOut` on the decorator says what the client gets back. FastAPI converts whatever the function returns into a `ReadingOut` and sends only its fields. This is how Chapter 16 makes sure the browser receives the cart and never the graph's whole state: if a handler returned something with extra fields, they would be dropped, not leaked.

**Errors.** `raise HTTPException(status.HTTP_404_NOT_FOUND, "...")` stops the request and sends that status with `{"detail": "..."}`. The `status` module just gives the numbers readable names. `status_code=201` on the `POST` decorator changes the success code to *201 Created*, the usual answer when something new was stored.

**Router.** `APIRouter(prefix="/weather")` groups related endpoints, and `app.include_router(weather_router)` plugs the group into the app. Inside the router, `@weather_router.get("/{city}")` is served at `/weather/{city}`. In a bigger app each router lives in its own file, as Chapter 16's `backend/routes.py` does.

**Dependency.** `user: str = Depends(current_user)` tells FastAPI to run `current_user` *before* `record_reading`, and to pass in what it returns. `current_user` itself depends on `HTTPBearer()`, which reads the `Authorization: Bearer <token>` header and answers `401` when it's missing, as the third request shows. A known token becomes a user name; an unknown one is stopped with your own `401`. `DEMO_TOKENS` stands in for a real login system, exactly as in Chapter 16. Because the check is a dependency, any endpoint that needs a login just adds the same parameter.

The status codes you'll see most often, from this listing and Chapter 16:

| Code | Name | When |
|---|---|---|
| 200 | OK | The default for a successful request |
| 201 | Created | Something new was stored |
| 401 | Unauthorized | No login, or a login the service doesn't recognize |
| 404 | Not Found | The thing in the path doesn't exist |
| 409 | Conflict | The request clashes with the current state, such as checking out an empty cart |
| 422 | Unprocessable Content | The input failed validation. FastAPI sends this for you |
| 500 | Internal Server Error | Your code raised an exception nobody caught |

---

## E.4 A graph behind an endpoint

Now the part the book is about. A graph behind a web service raises three new questions: when to build the graph, how to run it without blocking other requests, and how to show progress while a long run is still going. Listing E.3 answers all three with a graph you already know, Chapter 2's two-node temperature converter (`scale` multiplies by 9/5, `shift` adds 32), so nothing distracts from the FastAPI side.

**Listing E.3** — *A LangGraph graph behind FastAPI, with a streaming endpoint. (Repo: `Appendix-Code/E-fastapi/graph_api.py`.)*
```python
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
```

```bash
uvicorn graph_api:app --app-dir "Appendix-Code/E-fastapi" --reload
```

```bash
curl -X POST http://127.0.0.1:8000/convert -H "Content-Type: application/json" -d '{"celsius": 25}'
curl -N -X POST http://127.0.0.1:8000/convert/stream -H "Content-Type: application/json" -d '{"celsius": 25}'
curl -X POST http://127.0.0.1:8000/convert -H "Content-Type: application/json" -d '{"celsius": -500}'
```

**Output**
```text
{"celsius":25.0,"fahrenheit":77.0}
{"scale": {"scaled": 45.0}}
{"shift": {"fahrenheit": 77.0}}
{"detail":[{"type":"greater_than_equal","loc":["body","celsius"],"msg":"Input should be greater than or equal to -273.15","input":-500,"ctx":{"ge":-273.15}}]}
```

**Building the graph once: the lifespan.** Compiling a graph on every request would waste time, and with a database checkpointer it would open a new connection every time. The `lifespan` function runs once when the server starts. Everything before `yield` is startup, and everything after it is shutdown. It stores the compiled graph on `app.state`, an empty object FastAPI gives you for exactly this, and each endpoint finds it again through `request.app.state.graph`. Chapter 16's backend uses the same lifespan to open its `AsyncPostgresSaver`, compile the graph with it, and close the connection at shutdown.

**`async def` and `ainvoke`.** The endpoints here are `async def`, and they call `await graph.ainvoke(...)`, the async version of `invoke`. While one request waits on a slow step, such as a model call, the server keeps answering other requests. In an `async def` endpoint, always use the async graph methods (`ainvoke`, `astream`). A plain `invoke` there would block the whole server until it finishes. Plain `def` endpoints, like those in Listings E.1 and E.2, are also fine: FastAPI runs them in a separate thread, so a blocking call inside one doesn't stop the server.

**Filtering the result.** The graph's final state has three fields: `celsius`, `scaled` and `fahrenheit`. `response_model=ConvertOut` lists only two, so `scaled`, the graph's working value, never reaches the client.

**Streaming.** `/convert/stream` returns a `StreamingResponse`, which sends each piece as soon as the function `yield`s it, instead of one answer at the end. Inside, `graph.astream(..., stream_mode="updates")` yields `{node_name: what_it_returned}` each time a node finishes, so the client sees `scale`'s result, then `shift`'s. Each update is written as one JSON object per line (the `application/x-ndjson` media type), which is easy for a client to read line by line. The `-N` option stops `curl` from waiting to collect the whole response before printing. In this tiny graph both lines arrive almost at once. With a model call in each node, they arrive seconds apart, and that's when streaming earns its place: the person watching sees progress instead of a spinner.

**CORS.** A web page served from one address (here, a development server on `localhost:3000`) is not allowed by the browser to call an API on another address unless the API says so. `CORSMiddleware` says so, for the origins you list. Without it, `curl` works but the browser blocks the call and shows a CORS error in its console. Keep the list to the addresses of your real front end, so other sites can't call your API from their visitors' browsers.

---

## E.5 Serving an AI model

The graphs in this book call a hosted model through an API: `ChatOpenAI` sends a request to OpenAI, so your FastAPI service needs only the key and the network. When you run a model yourself, there are two common ways to put it behind FastAPI. The author's fastapi-ai-apis repository has one runnable example of each:

| Way | How it works | Good for | Example |
|---|---|---|---|
| Load the model inside FastAPI | The model is loaded once in the lifespan, like the graph in Listing E.3, and each request calls it directly | Small models that fit beside your API, one server to run | `fastapi-sentiment/` (a Hugging Face sentiment model) |
| A separate model server | A dedicated server such as vLLM runs the model, often on a GPU. FastAPI builds the prompt, calls that server over HTTP, and parses the reply | Large language models, or several APIs sharing one model | `sentiment_app_vllm/` (three servers: page, FastAPI, vLLM) |

The second shape is the same one this book uses with OpenAI, only with the model server on your own machine. Your FastAPI code stays small, and the model can be scaled or replaced without touching it.

Two other FastAPI features appear in that repository but not in this book. HTML forms send `Form(...)` fields instead of JSON and need one more package, `python-multipart`. And `Jinja2Templates` serves HTML pages from the same app. See its `fastapi-multipage-app/` and `fastapi-templates/` folders.

---

## E.6 Cheat-sheet and common errors

Here is everything from the three listings on one page, with the listing that shows each piece:

- `app = FastAPI(title="...")` — Creates the app; the title shows on `/docs`. *(Listing E.1)*
- `@app.get("/path")`, `@app.post(...)` — Registers an endpoint for a method and path. *(Listing E.1)*
- `def f(item_id: int)` with `"/items/{item_id}"` — Path parameter, converted to the hinted type. *(Listing E.1)*
- `def f(q: str = "x")` — Optional query parameter, `?q=...`. *(Listing E.1)*
- `def f(body: MyModel)` — JSON body, validated by the Pydantic model. *(Listing E.2)*
- `@app.post(..., response_model=Out, status_code=201)` — What the client gets back, and the success code. *(Listing E.2)*
- `raise HTTPException(404, "...")` — Stops the request with that status and `{"detail": "..."}`. *(Listing E.2)*
- `router = APIRouter(prefix="/x")` + `app.include_router(router)` — Groups endpoints under a common path. *(Listing E.2)*
- `user = Depends(current_user)` — Runs another function first and passes its result. *(Listing E.2)*
- `HTTPBearer()` — Reads `Authorization: Bearer <token>`; `401` if missing. *(Listing E.2)*
- `FastAPI(lifespan=lifespan)` with `@asynccontextmanager` — Code that runs once at startup and shutdown. *(Listing E.3)*
- `app.state.x` / `request.app.state.x` — Keeps a shared object, such as a compiled graph. *(Listing E.3)*
- `async def` + `await graph.ainvoke(...)` — Runs a graph without blocking other requests. *(Listing E.3)*
- `StreamingResponse(generator, media_type=...)` — Sends pieces as they're ready. *(Listing E.3)*
- `app.add_middleware(CORSMiddleware, allow_origins=[...])` — Lets a web page on another address call the API. *(Listing E.3)*
- `uvicorn module:app --reload` — Runs the app, restarting on every save. *(Listing E.1)*
- `/docs` — Interactive documentation, generated for you. *(Listing E.1)*

When something goes wrong, it's usually one of these:

| What you see | Why | Fix |
|---|---|---|
| `ERROR: [Errno 48] error while attempting to bind on address ('127.0.0.1', 8000): address already in use` (Errno 98 on Linux) | Another server, often an old uvicorn, already uses port 8000 | Stop it, or start this one with `--port 8001` |
| `Error loading ASGI app. Could not import module "hello_api"` | uvicorn can't find the file | Run from the repository root with `--app-dir`, or `cd` into the file's folder |
| `422 Unprocessable Content` | The input failed a type or `Field` rule | Read `"loc"` and `"msg"` in the response: they name the field and the rule |
| `422` with `"loc": ["body"]` and `"Field required"` | The request sent no body | Add the JSON with `-d '{...}'` |
| `422` with `"Input should be a valid dictionary or object to extract fields from"` | The body was sent without `Content-Type: application/json`, so it arrived as plain text | Add `-H "Content-Type: application/json"` |
| `401 {"detail":"Not authenticated"}` | The `Authorization: Bearer ...` header is missing | Add the header |
| The browser console says *blocked by CORS policy* | The page's address isn't in `allow_origins` | Add it to `CORSMiddleware` |
| `/stream` prints everything at the end | `curl` collects the response before printing | Add `-N` |
| The server stops answering during a model call | A blocking call such as `graph.invoke` inside an `async def` endpoint | Use `await graph.ainvoke(...)`, or make the endpoint a plain `def` |

That's the FastAPI you need for Chapter 16. Its backend uses every row of the first table, plus a PostgreSQL checkpointer opened in the lifespan, which Appendix F sets up.

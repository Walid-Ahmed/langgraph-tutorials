<div align="center">

#  Smart Travel Planner

### A multi-agent AI travel advisor built on the **SubAgents pattern**

*One supervisor agent. Four specialists. One cohesive trip plan.*

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.3+-1C3C3C?logo=langchain&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-FF6F00)
![Pattern](https://img.shields.io/badge/pattern-SubAgents-6E56CF)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

---

## 📖 The 30-second version

You type one sentence:

> 💬 *"Plan a 5-day trip to Tokyo for me and my wife. We love food and culture. Mid-range budget, around $3000 total."*

A **Supervisor Agent** (your "travel advisor") reads it, decides which specialists it needs, calls them one by one, and
weaves everything back into a single day-by-day plan with flights, a hotel, activities, a budget and travel tips.

```
   YOU ──▶ SUPERVISOR ──▶ ✈️  flights  🏨 hotels  🎯 activities  📅 itinerary ──▶ ONE TRIP PLAN
             (advisor)         └──────────── 4 specialist subagents ───────────┘
```

👉 **Want to see the output first?** Jump to [Sample travel plan](#7--sample-output-a-real-generated-plan).

---

## 🧭 Table of contents

| Section | What you'll learn |
| --- | --- |
| [1. What it is](#1--what-it-is) | The problem, inputs and outputs |
| [2. Architecture](#2--architecture) | The agent topology, visually |
| [3. How one request flows](#3--how-one-request-flows) | Step-by-step through the system |
| [4. Meet the agents](#4--meet-the-agents) | Each agent's role, prompt and tools |
| [5. Project structure](#5--project-structure) | Which file does what |
| [6. Quickstart](#6--quickstart) | Install and run in 4 commands |
| [7. Sample output](#7--sample-output-a-real-generated-plan) | A complete generated travel plan |
| [8. HTTP API](#8--http-api-fastapi) | Every endpoint, with curl examples |
| [9. Why the SubAgents pattern?](#9--why-the-subagents-pattern) | The design decision, with alternatives |
| [10. How it's implemented](#10--how-its-implemented) | Code-level walkthrough |
| [11. Data layer](#11--data-layer-mock--real-apis) | Mock data → real travel APIs |
| [12. Build phases](#12--build-phases) | How the project was assembled |
| [13. Extending it](#13--extending-it) | Add your own subagent |
| [14. Known limitations](#14--known-limitations) | Honest list of rough edges |
| [15. What changed in v2.0](#15--what-changed-in-v20) | The refactor: new layout, fixed bugs |

---

## 1. 🎯 What it is

The Smart Travel Planner turns a **single natural-language request** into a **complete trip plan** through
conversation. It is a reference implementation of the SubAgents multi-agent pattern — the travel domain is
the excuse; the architecture is the point.

<table>
<tr><th width="50%">📥 You give it</th><th width="50%">📤 It gives you back</th></tr>
<tr><td>

- Destination
- Travel dates
- Number of travelers
- Traveler type (couple / family / solo)
- Budget
- Interests & preferences

</td><td>

- ✈️ Flight recommendations
- 🏨 Hotel recommendations *with reasoning*
- 🎯 Curated activities & restaurants
- 📅 Day-by-day itinerary with timings
- 💰 Budget breakdown
- 💡 Practical travel tips

</td></tr>
</table>

And because the supervisor keeps conversation memory, you can keep going:

> 💬 *"What about adding a day trip to Mt. Fuji?"* → it remembers the whole existing plan.

---

## 2. 🏗️ Architecture

```mermaid
flowchart TD
    U([👤 User]):::user

    S["🧠 <b>SUPERVISOR AGENT</b><br/><i>The Travel Advisor</i><br/>• parses the request<br/>• routes to specialists<br/>• synthesizes the plan<br/>• remembers the conversation"]:::sup

    F["✈️ <b>FLIGHTS</b><br/>agent"]:::sub
    H["🏨 <b>HOTELS</b><br/>agent"]:::sub
    A["🎯 <b>ACTIVITIES</b><br/>agent"]:::sub
    I["📅 <b>ITINERARY</b><br/>agent"]:::sub

    FT["search_flights<br/>compare_flight_prices"]:::tool
    HT["search_hotels<br/>get_hotel_recommendation"]:::tool
    AT["search_activities<br/>search_restaurants<br/>get_activity_recommendations"]:::tool
    IT["create_daily_schedule<br/>optimize_route<br/>generate_trip_summary"]:::tool

    D[("🗄️ mock_data.py<br/>flights · hotels<br/>activities · restaurants")]:::data
    M[("💾 InMemorySaver<br/>conversation memory")]:::mem

    U <-->|"natural language"| S
    S <-.-> M
    S -->|"@tool call"| F
    S -->|"@tool call"| H
    S -->|"@tool call"| A
    S -->|"@tool call"| I
    F --> FT
    H --> HT
    A --> AT
    I --> IT
    FT --> D
    HT --> D
    AT --> D

    classDef user fill:#1f2937,stroke:#111827,color:#fff
    classDef sup fill:#6E56CF,stroke:#4c3a9e,color:#fff
    classDef sub fill:#0ea5e9,stroke:#0369a1,color:#fff
    classDef tool fill:#f1f5f9,stroke:#94a3b8,color:#0f172a
    classDef data fill:#fbbf24,stroke:#b45309,color:#1f2937
    classDef mem fill:#34d399,stroke:#047857,color:#1f2937
```

**Three rules that define this architecture:**

| 🔑 Rule | What it means |
| --- | --- |
| **Only the supervisor talks to you** | Subagents never address the user. One consistent advisor persona. |
| **Subagents are stateless tools** | Each is wrapped with `@tool` and gets a *fresh* context every call — no cross-domain pollution. |
| **Only the final text comes back** | A subagent's internal reasoning stays inside it; the supervisor receives just the final text, read by the shared `message_text()` helper. |

---

## 3. 🔄 How one request flows

```mermaid
sequenceDiagram
    autonumber
    actor U as 👤 User
    participant S as 🧠 Supervisor
    participant F as ✈️ Flights
    participant H as 🏨 Hotels
    participant A as 🎯 Activities
    participant I as 📅 Itinerary
    participant M as 💾 Memory

    U->>S: "5-day Tokyo trip, couple, food & culture, $3000"
    Note over S: Parse → destination, duration,<br/>travelers, interests, budget

    S->>F: "Find flights to Tokyo, ~$800–900/person"
    F-->>S: flight options + trade-offs

    S->>H: "Couple-friendly Tokyo hotels, $150–200/night"
    H-->>S: top pick + runner-up

    S->>A: "Food & cultural activities in Tokyo, 5 days"
    A-->>S: activities + restaurants

    S->>I: "Build 5-day itinerary from [flight] [hotel] [activities]"
    I-->>S: day-by-day schedule + summary

    Note over S: Synthesize into one cohesive plan
    S->>M: checkpoint conversation
    S-->>U: 🌏 Complete travel plan

    U->>S: "Add a day trip to Mt. Fuji?"
    M-->>S: prior plan restored
    S-->>U: revised plan (no re-asking)
```

For a **partial** request (*"just find me hotels in Paris"*), the supervisor calls **one** specialist and skips the rest —
routing is a decision the LLM makes per turn, not a hard-coded pipeline.

---

## 4. 🤖 Meet the agents

```mermaid
flowchart LR
    R["🌏 <b>Travel Planner</b>"]:::root

    R --> S["🧠 <b>Supervisor</b><br/>stateful · checkpointer<br/>4 wrapped subagents<br/>synthesis + follow-ups"]:::sup
    R --> F["✈️ <b>Flights</b><br/>routes · airlines<br/>pricing · layovers<br/><b>2 tools</b>"]:::sub
    R --> H["🏨 <b>Hotels</b><br/>neighborhoods<br/>amenities · traveler fit<br/><b>2 tools</b>"]:::sub
    R --> A["🎯 <b>Activities</b><br/>attractions · culture<br/>restaurants · cuisine<br/><b>3 tools</b>"]:::sub
    R --> I["📅 <b>Itinerary</b><br/>day scheduling<br/>route optimization<br/><b>3 tools</b>"]:::sub

    classDef root fill:#1f2937,stroke:#111827,color:#fff
    classDef sup fill:#6E56CF,stroke:#4c3a9e,color:#fff
    classDef sub fill:#0ea5e9,stroke:#0369a1,color:#fff
```

### 🧠 Supervisor Agent — *"the Travel Advisor"*

| Aspect | Details |
| --- | --- |
| **Role** | Central coordinator and the only agent the user sees |
| **Persona** | Professional, friendly travel advisor |
| **Responsibilities** | Parse requirements → choose subagents → synthesize results → handle follow-ups |
| **State** | **Stateful** — conversation history via `InMemorySaver` checkpointer |
| **Tools** | `search_flights` · `search_hotels` · `search_activities` · `create_itinerary` (all wrapped subagents) |
| **Source** | [travel_planner/agents/supervisor.py](travel_planner/agents/supervisor.py) |

> *Prompt focus:* "You are a professional travel planning assistant. Coordinate specialists to create comprehensive
> travel plans. Be conversational, make specific recommendations, and consider budget and preferences throughout."

<details>
<summary><b>✈️ Flights Agent</b> — flight search specialist (click to expand)</summary>

| Aspect | Details |
| --- | --- |
| **Domain** | Air travel search and recommendations |
| **Expertise** | Routes, airlines, pricing, layovers, travel times |
| **State** | Stateless (fresh context each call) |
| **Source** | [travel_planner/agents/flights.py](travel_planner/agents/flights.py) |

| Tool | Purpose | Parameters |
| --- | --- | --- |
| `search_flights` | Find available flights | `destination`, `budget_max`, `preferred_stops` |
| `compare_flight_prices` | Cheapest vs. best-value summary | `destination` |

> *Prompt focus:* find the best flights considering budget, duration and convenience; highlight the trade-offs
> between cheapest, fastest and most comfortable.

</details>

<details>
<summary><b>🏨 Hotels Agent</b> — accommodation specialist (click to expand)</summary>

| Aspect | Details |
| --- | --- |
| **Domain** | Accommodation search and recommendations |
| **Expertise** | Hotels, neighborhoods, amenities, traveler types |
| **State** | Stateless (fresh context each call) |
| **Source** | [travel_planner/agents/hotels.py](travel_planner/agents/hotels.py) |

| Tool | Purpose | Parameters |
| --- | --- | --- |
| `search_hotels` | Find available hotels | `destination`, `budget_per_night`, `traveler_type` |
| `get_hotel_recommendation` | Personalized top pick + runner-up | `destination`, `traveler_type`, `priority` |

> *Prompt focus:* match accommodation to the traveler profile — families need space and kid-friendly amenities,
> couples want romantic settings, budget travelers need value. Location matters.

</details>

<details>
<summary><b>🎯 Activities Agent</b> — experiences specialist (click to expand)</summary>

| Aspect | Details |
| --- | --- |
| **Domain** | Things to do, attractions, restaurants |
| **Expertise** | Local experiences, cuisine, cultural sites, entertainment |
| **State** | Stateless (fresh context each call) |
| **Source** | [travel_planner/agents/activities.py](travel_planner/agents/activities.py) |

| Tool | Purpose | Parameters |
| --- | --- | --- |
| `search_activities` | Find activities | `destination`, `interests`, `budget_max` |
| `search_restaurants` | Find dining options | `destination`, `cuisine`, `price_range` |
| `get_activity_recommendations` | Curated list for a trip style | `destination`, `trip_style`, `num_days` |

> *Prompt focus:* mix popular attractions with hidden gems; consider interests, energy levels and logistics —
> don't recommend activities on opposite sides of the city on the same day.

</details>

<details>
<summary><b>📅 Itinerary Agent</b> — schedule optimizer (click to expand)</summary>

| Aspect | Details |
| --- | --- |
| **Domain** | Schedule optimization and trip organization |
| **Expertise** | Day planning, route optimization, pacing, logistics |
| **State** | Stateless (fresh context each call) |
| **Source** | [travel_planner/agents/itinerary.py](travel_planner/agents/itinerary.py) |

| Tool | Purpose | Parameters |
| --- | --- | --- |
| `create_daily_schedule` | Organize activities into days & time slots | `activities`, `hotel_location`, `trip_pace` |
| `optimize_route` | Suggest an efficient visiting order | `locations` |
| `generate_trip_summary` | Render the full trip document | `destination`, `num_days`, `flight_info`, `hotel_info`, `activities_info`, `total_budget` |

**Pacing is built in** — `trip_pace` controls how many slots fill each day:

| Pace | Slots/day | Time slots |
| --- | --- | --- |
| `relaxed` | 2 | 10:00–13:00 · 15:00–18:00 |
| `moderate` *(default)* | 3 | 09:00–12:00 · 14:00–17:00 · 19:00–21:00 |
| `packed` | 4 | 08:00–10:30 · 11:00–13:30 · 14:30–17:00 · 18:00–21:00 |

> *Prompt focus:* a realistic, enjoyable schedule — not an exhausting checklist. Geographic flow, rest time,
> high-energy activities earlier. Quality over quantity.

</details>

### 📊 At-a-glance summary

| Component | Type | Tools | State |
| --- | --- | :---: | --- |
| 🧠 **Supervisor** | Orchestrator | 4 wrapped subagents | **Stateful** (checkpointer) |
| ✈️ **Flights Agent** | Specialist | 2 | Stateless |
| 🏨 **Hotels Agent** | Specialist | 2 | Stateless |
| 🎯 **Activities Agent** | Specialist | 3 | Stateless |
| 📅 **Itinerary Agent** | Specialist | 3 | Stateless |

---

## 5. 📁 Project structure

Everything lives in one package, `travel_planner/`, with a single level of nesting. The two files at the
root are thin entry points, kept so `python main.py` and `uvicorn api:app` work exactly as before.

```
MlopsMena_travel_planner/
│
├── main.py                 🚀 CLI entry point    → travel_planner.cli      (6 lines)
├── api.py                  🌐 ASGI entry point   → travel_planner.api      (13 lines)
│
├── travel_planner/         📦 THE PACKAGE
│   ├── __init__.py            exports settings + create_supervisor_agent
│   ├── config.py           ⚙️  settings + .env — the only module that reads the environment
│   ├── prompts.py          📝 all five system prompts, in one place
│   ├── messages.py         🔤 message_text() · tools_used() — LangChain message helpers
│   ├── schemas.py          📐 Pydantic request/response models
│   ├── service.py          🧰 PlannerService — the planner, with no HTTP attached
│   ├── api.py              🌐 FastAPI routes (thin — all state lives in the service)
│   ├── cli.py              💬 interactive REPL, streams agent steps
│   ├── mock_data.py        🗄️ mock travel data + get_flights/hotels/activities/restaurants()
│   │
│   └── agents/             🤖 THE AGENTS
│       ├── __init__.py        SPECIALISTS registry + build_specialists()
│       ├── supervisor.py   🧠 supervisor + the four @tool specialist wrappers
│       ├── flights.py      ✈️  search_flights · compare_flight_prices
│       ├── hotels.py       🏨 search_hotels · get_hotel_recommendation
│       ├── activities.py   🎯 search_activities · search_restaurants · get_activity_recommendations
│       └── itinerary.py    📅 create_daily_schedule · optimize_route · generate_trip_summary
│
├── postman_collection.json 📮 importable API tests — health · conversation · memory control
├── requirements.txt        📦 langchain · langgraph · fastapi · uvicorn · python-dotenv
├── .env.example            🔑 template for your API key
└── README.md               📖 you are here
```

**What each layer is responsible for:**

| Layer | Files | Knows about |
| --- | --- | --- |
| 🚪 **Entry points** | `main.py` · `api.py` | Nothing but the package |
| 🖥️ **Transport** | `cli.py` · `api.py` · `schemas.py` | How to talk to a human or over HTTP |
| 🧰 **Service** | `service.py` | Building the agents once, and running one request |
| 🤖 **Agents** | `agents/*` | Travel domain logic and routing |
| 🗄️ **Data** | `mock_data.py` | Where travel data comes from |
| ⚙️ **Shared** | `config.py` · `prompts.py` · `messages.py` | Used by any layer, depends on none |

**Dependency direction** — every arrow points down; nothing points back up:

```mermaid
flowchart TD
    E1["main.py"]:::entry --> CLI["cli.py<br/><i>REPL</i>"]:::app
    E2["api.py"]:::entry --> API["travel_planner/api.py<br/><i>FastAPI routes</i>"]:::app
    API --> SVC["service.py<br/><i>PlannerService</i>"]:::app
    CLI --> SUP["agents/supervisor.py<br/><i>orchestration</i>"]:::agent
    SVC --> SUP
    SUP --> REG["agents/__init__.py<br/><i>SPECIALISTS registry</i>"]:::agent
    REG --> SPEC["flights · hotels<br/>activities · itinerary"]:::agent
    SPEC --> D[("mock_data.py")]:::data

    SH["⚙️ config.py · prompts.py · messages.py"]:::shared
    CLI -.-> SH
    API -.-> SH
    SVC -.-> SH
    SUP -.-> SH

    classDef entry fill:#1f2937,stroke:#111827,color:#fff
    classDef app fill:#6E56CF,stroke:#4c3a9e,color:#fff
    classDef agent fill:#0ea5e9,stroke:#0369a1,color:#fff
    classDef data fill:#fbbf24,stroke:#b45309,color:#1f2937
    classDef shared fill:#f1f5f9,stroke:#94a3b8,color:#0f172a
```

---

## 6. ⚡ Quickstart

### Prerequisites

- Python **3.10+** (the code uses `int | None` union syntax)
- An **OpenAI API key** (default model: `openai:gpt-4o-mini`)

### Install & run

```bash
# 1 ── create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2 ── install dependencies
pip install -r requirements.txt

# 3 ── provide your API key
cp .env.example .env               # then open .env and paste your key in
#   (exporting it still works too: export OPENAI_API_KEY='sk-...')

# 4 ── go
python main.py
```

> ✅ **About `.env`:** **both** entry points load it. [`travel_planner/config.py`](travel_planner/config.py) loads `.env` from the project root on import, and
> every other module imports `config`, so the CLI and the API get credentials the same way.
>
> *In v1 only the API did, and `python main.py` failed with `Missing credentials` unless you exported the key by hand.*

### Using a different model

Set it in `.env` — **no code change**, and both the CLI and the API pick it up:

```bash
TRAVEL_PLANNER_MODEL=anthropic:claude-sonnet-4-5   # or openai:gpt-4o, groq:llama-3.3-70b, ...
ANTHROPIC_API_KEY=sk-ant-...
```

Any string `init_chat_model` accepts works; install that provider package too
(e.g. `pip install langchain-anthropic`). [`config.py`](travel_planner/config.py) maps each provider to the
key it needs, so a missing one is reported **by name** instead of failing somewhere deep in the stack.

To override for a single agent, pass it explicitly:

```python
from travel_planner import create_supervisor_agent

supervisor = create_supervisor_agent(model_name="openai:gpt-4o")
```

*In v1 the model was hard-coded in `main.py`, so `TRAVEL_PLANNER_MODEL` changed the API's model but not the REPL's.*

### What you'll see

```
======================================================================
SMART TRAVEL PLANNER - Interactive Mode
======================================================================

Initializing agents....
✅ Ready! Type your planning questions.

Commands: 'quit' to exit, 'new' for new conversation

👤 You: Plan a 5-day trip to Tokyo for me and my wife. We love food and culture. Budget ~$3000.
📝 User: Plan a 5-day trip to Tokyo ...
--------------------------------------------------
🔧 Calling: search_flights
🔧 Calling: search_hotels
🔧 Calling: search_activities
🔧 Calling: create_itinerary

🤖 Assistant:
...the complete plan...
```

| Command | Effect |
| --- | --- |
| *any sentence* | Sent to the supervisor; tool calls stream live as `🔧 Calling: ...` |
| `new` | Starts a fresh `thread_id` → clears conversation memory |
| `quit` | Exits (so does <kbd>Ctrl</kbd>+<kbd>C</kbd>) |

> 🌐 **Prefer HTTP?** The same agents are exposed as a two-endpoint API — `uvicorn api:app --reload`,
> then browse <http://127.0.0.1:8000/docs>. See [section 8](#8--http-api-fastapi).

> 📍 **Mock data covers Tokyo and Paris.** Ask for anywhere else and the tools report "no flights/hotels found" —
> see [Data layer](#11--data-layer-mock--real-apis) to add destinations or wire up real APIs.

---

## 7. 📋 Sample output: a real generated plan

This is an actual end-to-end result for a 5-day Tokyo trip — flights, hotel, day-by-day activities, budget and tips,
all synthesized by the supervisor from the four specialists.

<details open>
<summary><b>🌏 TRIP TO TOKYO — 5-Day Itinerary</b> (click to collapse)</summary>

### ✈️ Flight details

| | |
| --- | --- |
| **Airline** | United Airlines |
| **Flight number** | UA839 |
| **Departure** | 10:00 AM (LA time) |
| **Arrival** | 2:15 PM next day (Tokyo time) |
| **Duration** | 12 h 15 m |
| **Price** | **$780 USD** (Economy) |

### 🏨 Accommodation

| | |
| --- | --- |
| **Hotel** | Shinjuku Granbell Hotel |
| **Location** | Shinjuku |
| **Rating** | ⭐ 4.3/5 (1,523 reviews) |
| **Price** | $120/night × 5 nights = **$600 total** |

### 🗓️ Activities & experiences

**Day 1 — Arrival in Tokyo**
- 🕒 09:00–12:00 · Check-in at Shinjuku Granbell Hotel
- 🕒 14:00–17:00 · Dinner at **Gonpachi Nishi-Azabu** *(famous for its lively atmosphere)*

**Day 2 — Food and culture**
- 🕒 09:00–12:00 · **Tsukiji Outer Market Food Tour** — $80
- 🕒 14:00–17:00 · **Senso-ji Temple & Asakusa Walking Tour** — $45
- 🕒 19:00–21:00 · Dinner at a local izakaya

**Day 3 — Exploring Harajuku**
- 🕒 09:00–12:00 · **Meiji Shrine & Harajuku Tour** — $35
- 🕒 14:00–17:00 · Explore the quirky shops of Harajuku
- 🕒 19:00–21:00 · Dinner at a local ramen shop

**Day 4 — Sushi and gardens**
- 🕒 09:00–12:00 · **Cooking class: sushi & bento making** — $95
- 🕒 14:00–17:00 · Relax in the **Imperial Palace East Gardens** — free
- 🕒 19:00–21:00 · Dinner at **Narisawa** *(2 Michelin stars)*

**Day 5 — Departure**
- 🕒 09:00–12:00 · Last-minute shopping in Shinjuku
- 🕒 14:00–17:00 · Head to the airport for the return flight

### 💰 Budget overview

| Category | Cost |
| --- | --- |
| ✈️ Flights | $780 |
| 🏨 Hotel | $600 |
| 🎯 Activities & tours | $260 |
| 🍽️ Dining | ~$300 |
| **Total** | **≈ $1,940** |

### 📝 Travel tips

- Check passport validity (6+ months recommended)
- Consider travel insurance
- Download offline maps
- Learn a few basic local phrases
- Keep copies of important documents

*Have an amazing trip! 🎉*

</details>

Notice what the supervisor did here: it didn't just paste four search results together. It **picked** one flight and
one hotel, **spread** the activities across days that make geographic sense, and **added** a budget table that spans
every specialist's output. That synthesis step is the whole reason for the pattern.

---

## 8. 🌐 HTTP API (FastAPI)

The REPL is one front end; the HTTP API is another. Both drive the **same** `PlannerService`, so they cannot
drift apart. [api.py](api.py) at the root is a three-line shim; the app itself is in
[travel_planner/api.py](travel_planner/api.py).

```bash
uvicorn api:app --reload          # or: python api.py
```

Then open **<http://127.0.0.1:8000/docs>** — FastAPI builds an interactive page where you can run both
endpoints without writing a request by hand.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | ❤️ Is the service up, and are the agents usable? |
| `POST` | `/plan` | 🌏 Send a travel request, get the generated plan back |

### ❤️ GET /health

```bash
curl http://127.0.0.1:8000/health
```

```json
{ "status": "ok", "model": "openai:gpt-4o-mini", "agents_ready": true, "detail": null }
```

Always returns **200**, so it works as a container or uptime probe. The body is what tells you the state:

| `status` | Meaning |
| --- | --- |
| `ok` | The supervisor and all four specialists were built and are ready |
| `degraded` | The agents could not be built — `detail` says why, e.g. `OPENAI_API_KEY is not set` |

That's deliberate: a missing API key shouldn't take the process down, and you shouldn't have to read server
logs to find out what's wrong.

### 🌏 POST /plan

Runs the whole multi-agent workflow and returns the finished plan.

```bash
curl -X POST http://127.0.0.1:8000/plan \
  -H 'Content-Type: application/json' \
  -d '{"message": "Plan a 5-day trip to Tokyo for me and my wife. We love food and culture. Mid-range budget, around $3000 total."}'
```

```json
{
  "thread_id": "858bb098-a2d1-4ad3-85a1-766a69a401ad",
  "reply": "🌏 TRIP TO TOKYO — 5-Day Itinerary ...",
  "tools_used": ["search_flights", "search_hotels", "search_activities", "create_itinerary"]
}
```

| Field | What it gives you |
| --- | --- |
| `reply` | The supervisor's synthesized plan — the same text the REPL prints (see [section 7](#7--sample-output-a-real-generated-plan)) |
| `tools_used` | Which specialists were called, in order — the routing decision, made visible. **Cumulative over the thread**, not just this turn (it is read from the whole checkpointed history) |
| `thread_id` | Send it back to ask a follow-up against the same conversation |

**Request body:** `message` (required, 1–4000 chars) and `thread_id` (optional).

**Follow-ups** work exactly as in the REPL — pass the `thread_id` back and the supervisor still has the
plan in context:

```bash
curl -X POST http://127.0.0.1:8000/plan \
  -H 'Content-Type: application/json' \
  -d '{"message": "Add a day trip to Mt. Fuji", "thread_id": "858bb098-..."}'
```

Omit `thread_id` to start fresh. The call blocks until every specialist has finished, so a full plan takes
as long as four agent calls plus synthesis — measured at **~40 s** for a complete trip, versus ~3 s when the
supervisor only asks a clarifying question.

> 🧵 **`thread_id` is the whole session.** There are no cookies and no auth — the server recognises a
> conversation by that string alone. Send no `thread_id` (or `null`, or `""`) and you get a brand-new,
> empty conversation every time. This is the most common surprise when testing by hand.

> 📝 **Give it dates.** The supervisor is told to ask clarifying questions when a request is vague, and it
> treats missing travel dates as vague — you get a question back and `tools_used: []`. Include dates to get
> a full plan. See [section 14](#14--known-limitations).

### 📮 Testing with Postman

[postman_collection.json](postman_collection.json) is importable as-is: **Import** → drop the file. It contains
a health check, a narrow request, a follow-up that proves memory, a full trip, and a control request that shows
memory is thread-scoped. A post-response script chains the `thread_id` automatically:

```javascript
pm.collectionVariables.set("thread_id", pm.response.json().thread_id);
```

Run the server **without `--reload`** while testing conversations — a reload rebuilds the process and silently
empties every thread, while the old `thread_id` still returns `200 OK`.

> 📍 Ask for a city outside the mock data (anything but **Tokyo** or **Paris**) and the plan comes back
> thin — the search tools report nothing found. See [section 11](#11--data-layer-mock--real-apis).

### Status codes

| Code | When |
| --- | --- |
| `200` | Plan generated |
| `422` | Bad request body — empty `message`, missing field, over 4000 chars |
| `502` | An agent ran and **failed** — usually the model provider; `detail` names the error |
| `503` | Agents are **unavailable** — usually a missing API key; `detail` says which variable |

The 502/503 split is the useful part: 503 means fix your configuration, 502 means the request reached the
agents and something upstream broke.

### Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | — | Required for the default model |
| `TRAVEL_PLANNER_MODEL` | `openai:gpt-4o-mini` | Any string `init_chat_model` accepts |

Both the API and the CLI load `.env`, through [`config.py`](travel_planner/config.py) — see
[.env.example](.env.example).

### Design notes

| Choice | Why |
| --- | --- |
| **Agents built once at startup** | A FastAPI `lifespan` builds the supervisor and specialists a single time; requests share them instead of paying initialization per call |
| **`def`, not `async def`** | Agent calls block. Plain `def` makes FastAPI run them in a worker thread, so one slow plan doesn't stall the event loop |
| **Degrade, don't crash** | A missing key leaves the app running and reportable through `/health`, rather than killing the process at boot |
| **Routes hold no state** | Everything stateful lives in `PlannerService`, so the endpoints are pure translation — and the planner can be driven from a test or a script with no server running |

---

## 9. 🧩 Why the SubAgents pattern?

<details open>
<summary><b>The requirements that drove the choice</b></summary>

| Requirement | Why it matters here |
| --- | --- |
| **Multiple domains** | Flights, hotels, activities and scheduling are genuinely distinct specializations |
| **Centralized orchestration** | Something must own the planning workflow end to end |
| **Single user persona** | The user should talk to *one* travel advisor, not a switchboard |
| **Context isolation** | A flight search shouldn't carry restaurant chatter in its context window |
| **Sequential dependencies** | Itinerary planning needs the other three results first |
| **Synthesis required** | The output must be one plan, not four appended search dumps |

</details>

<details>
<summary><b>Patterns considered — and why they lost</b></summary>

| Pattern | Verdict | Reasoning |
| --- | :---: | --- |
| **Handoffs** | ❌ | Sequential transfers feel bureaucratic, no parallelism; users don't want to be passed between "departments" |
| **Skills** | ❌ | Shared context bloats; tool overload risk; weak isolation between domains |
| **Router** | ⚠️ | Stateless by default → poor at follow-ups, and travel planning is inherently conversational |
| **SubAgents** | ✅ | Centralized control, conversational, isolated contexts, natural synthesis |

**The five deciding factors**

| # | Factor | Why SubAgents answers it |
| :-: | --- | --- |
| 1 | **User experience** | One "travel advisor" voice — no transfers, no faceless search box |
| 2 | **Orchestration complexity** | *"Search activities before or after confirming the hotel?"* — supervisor reasoning decides dynamically |
| 3 | **Synthesis requirement** | The supervisor weaves components into a plan instead of concatenating results |
| 4 | **Conversation continuity** | *"What about adding a day trip?"* needs memory of the existing plan |
| 5 | **Specialist focus** | Each domain gets a focused prompt and tool set, not a jack-of-all-trades |

</details>

<details>
<summary><b>Accepted trade-offs</b> (nothing is free)</summary>

| ✅ What we gain | ⚠️ What we pay |
| --- | --- |
| One consistent advisor persona | An extra LLM call for supervisor synthesis |
| Dynamic orchestration by the supervisor | Slightly higher latency than a single agent |
| Natural synthesis of all results | A more complex architecture to reason about |
| Conversation continuity for follow-ups | Subagents can't talk to the user directly |
| Focused context per specialist | More prompt surface area to maintain |
| Parallel execution possible | |

</details>

### 💡 The four takeaways

| | |
| --- | --- |
| 🎯 **Centralized control** | The supervisor makes every routing decision and owns conversation state |
| 🔒 **Context isolation** | Each subagent runs in fresh context — no cross-domain pollution |
| 🔄 **Natural synthesis** | Results become cohesive recommendations, not concatenated data |
| 💬 **Conversation continuity** | The checkpointer enables real multi-turn planning |

---

## 10. 🔧 How it's implemented

### The pattern in four lines

```python
# travel_planner/agents/supervisor.py — the supervisor's "tools" ARE the subagents
supervisor = create_agent(
    model,
    tools=[search_flights, search_hotels, search_activities, create_itinerary],
    system_prompt=SUPERVISOR_PROMPT,
    checkpointer=InMemorySaver(),   # ← conversation memory
)
```

### Wrapping a subagent as a tool

The whole trick: a `@tool` function invokes a full agent and returns only its **final text**.

```python
def build_supervisor_tools(specialists):
    """The tools close over the specialists they were built with."""

    @tool
    def search_flights(request: str) -> str:
        """Search for flights to a destination.

        Pass full context: destination, dates, budget, preferences.
        Example: "Find flights to Tokyo, budget $800, prefer direct"
        """
        return _ask(specialists["flights"], request)

    ...
    return [search_flights, search_hotels, search_activities, create_itinerary]


def _ask(agent, request: str) -> str:
    result = agent.invoke({"messages": [{"role": "user", "content": request}]})
    return message_text(result["messages"][-1])   # ← final text only, no inner reasoning
```

> 📌 The **docstring is the interface.** It's what the supervisor's LLM reads to decide when to call this subagent and
> what context to pass — treat it as prompt engineering, not documentation.

### Wrapper design decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| **Input** | Natural-language `request: str` | Lets the supervisor pass rich, flexible context |
| **Output** | Final text only | The supervisor doesn't need the subagent's internal reasoning |
| **State** | Stateless subagents | Fresh context prevents cross-contamination |
| **Invocation** | Synchronous | The supervisor needs results before it can continue |
| **Instantiation** | Explicit, via a closure | `build_supervisor_tools(specialists)` captures the agents it was given. *v1 used a module-level `_agents` global, which could silently build specialists on a different model than the supervisor* |

### API reference used

| Component | Import |
| --- | --- |
| Create an agent | `from langchain.agents import create_agent` |
| Define a tool | `from langchain.tools import tool` |
| Initialize a model | `from langchain.chat_models import init_chat_model` |
| Conversation memory | `from langgraph.checkpoint.memory import InMemorySaver` |

### Memory & threads

Memory is keyed by `thread_id`. [cli.py](travel_planner/cli.py) generates a UUID per conversation and passes it on every call:

```python
thread_id = str(uuid.uuid4())
config = {"configurable": {"thread_id": thread_id}}
agent.stream({"messages": [...]}, config=config)
```

Typing `new` in the REPL mints a fresh UUID — which is exactly how you "forget" a conversation.
`InMemorySaver` is **process-local**: everything is lost on exit. For persistence, swap in a LangGraph
SQLite or Postgres checkpointer.

---

## 11. 🗄️ Data layer: mock → real APIs

Today every tool reads from in-memory dictionaries in [travel_planner/mock_data.py](travel_planner/mock_data.py), looked up by
lowercased city name:

```python
MOCK_FLIGHTS = {"tokyo": [...], "paris": [...]}

def get_flights(destination: str) -> list:
    return MOCK_FLIGHTS.get(destination.lower(), [])
```

| Data type | Mock implementation | Production replacement |
| --- | --- | --- |
| ✈️ Flights | `MOCK_FLIGHTS` | Amadeus · Skyscanner · Google Flights |
| 🏨 Hotels | `MOCK_HOTELS` | Booking.com · Hotels.com · Airbnb |
| 🎯 Activities | `MOCK_ACTIVITIES` | TripAdvisor · Viator · GetYourGuide |
| 🍽️ Restaurants | `MOCK_RESTAURANTS` | Yelp · Google Places |

**To go live, you only touch this one file.** Keep the four `get_*()` signatures and every agent above keeps working:

```python
def get_flights(destination: str) -> list:
    return amadeus_client.shopping.flight_offers_search.get(...)  # same shape out
```

**To add a destination**, append an entry to each dict under a new lowercase key — no agent code changes needed.

---

## 12. 📅 Build phases

```mermaid
flowchart LR
    P1["<b>Phase 1</b><br/>Data & Tools<br/><i>mock data +<br/>tool functions</i>"] --> P2["<b>Phase 2</b><br/>Subagents<br/><i>4 specialists with<br/>focused prompts</i>"]
    P2 --> P3["<b>Phase 3</b><br/>Wrapping<br/><i>subagents as<br/>@tool functions</i>"]
    P3 --> P4["<b>Phase 4</b><br/>Supervisor<br/><i>orchestrator +<br/>memory</i>"]
    P4 --> P5["<b>Phase 5</b><br/>Integration<br/><i>end-to-end run,<br/>docs</i>"]

    classDef p fill:#6E56CF,stroke:#4c3a9e,color:#fff
    class P1,P2,P3,P4,P5 p
```

| Phase | Focus | Deliverables |
| --- | --- | --- |
| **1** | Data & tools | Mock travel data (flights, hotels, activities, restaurants) + tool functions per domain |
| **2** | Subagents | Four specialized agents with focused prompts |
| **3** | Wrapping | Subagents exposed to the supervisor via the `@tool` decorator |
| **4** | Supervisor | Orchestrating agent with all four subagent tools and conversation memory |
| **5** | Integration | End-to-end run, interactive REPL, documentation |

---

## 13. 🧱 Extending it

### Add a new subagent

Say you want a **💱 Budget Agent** that handles currency conversion and cost tracking. Four small steps,
and only one of them touches existing code.

**Step 1 — write the specialist** → `travel_planner/agents/budget.py`

```python
from langchain.agents import create_agent
from langchain.tools import tool

from travel_planner.prompts import BUDGET_AGENT_PROMPT


@tool
def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    """Convert an amount between two currencies."""
    ...


def create_budget_agent(model):
    return create_agent(model, tools=[convert_currency], system_prompt=BUDGET_AGENT_PROMPT)
```

**Step 2 — add its prompt** → `travel_planner/prompts.py`

```python
BUDGET_AGENT_PROMPT = """You are a travel budget specialist. ..."""
```

**Step 3 — register it** → one line in `travel_planner/agents/__init__.py`

```python
from travel_planner.agents.budget import create_budget_agent

SPECIALISTS = {
    ...,
    "budget": create_budget_agent,     # ← that is the whole registration
}
```

`build_specialists()` now builds it automatically for every supervisor.

**Step 4 — expose it to the supervisor** → in `build_supervisor_tools()`

```python
@tool
def manage_budget(request: str) -> str:
    """Convert currencies and track trip costs against a budget.

    Example: "Convert $3000 to JPY and break it down across 5 days"
    """
    return _ask(specialists["budget"], request)
```

...and add `manage_budget` to the returned list.

**Don't skip:** mention the new capability in `SUPERVISOR_PROMPT` ([prompts.py](travel_planner/prompts.py))
so the supervisor knows it exists. The tool docstring tells it *how* to call; the system prompt tells it *that
it can*.

### Other natural extensions

| Idea | Where to start |
| --- | --- |
| 🌐 Real travel APIs | Replace the `get_*()` bodies in [travel_planner/mock_data.py](travel_planner/mock_data.py) |
| 💾 Persistent memory | Swap `InMemorySaver` for a SQLite/Postgres checkpointer |
| ⚡ Parallel subagent calls | Let the supervisor fan out flights + hotels + activities concurrently |
| 🌍 Web or chat UI | Point a frontend at the [HTTP API](#8--http-api-fastapi); add streaming with `agent.stream()` for live tool calls |
| 🧪 Tests | Assert tool outputs against the mock data — no LLM needed for the tool layer |

---

## 14. ⚠️ Known limitations

Worth knowing before you build on this — it's a pattern demo, not a product:

| Area | Limitation |
| --- | --- |
| 🌍 **Coverage** | Mock data exists only for **Tokyo** and **Paris** |
| 💾 **Memory** | `InMemorySaver` is process-local — conversations vanish on exit, and on every `--reload` |
| 📝 **Vague requests stall** | The supervisor treats a trip request with no **dates** as vague: it asks a question and calls no specialist (`tools_used: []`). Drop the "ask clarifying questions" line from `SUPERVISOR_PROMPT` if you would rather it always assume and proceed |
| 🎲 **Routing is not guaranteed** | Even with full details, the supervisor sometimes writes the itinerary itself instead of calling `create_itinerary`. Tool choice is a model decision, not a pipeline |
| 🗺️ **Route optimization** | `optimize_route` returns Tokyo-specific hard-coded advice rather than real geo analysis |
| 🧵 **Concurrency** | Subagents are invoked synchronously, one after another |
| 🌐 **API scope** | No auth, rate limiting or CORS — fine locally, not for public deployment |
| 📦 **Packaging** | No `pyproject.toml`; run from the project root so `travel_planner/` is importable |
| 🧪 **Tests** | No automated suite yet. [postman_collection.json](postman_collection.json) covers the API by hand |

---

## 15. 🆕 What changed in v2.0

The project was reorganised from flat top-level modules into a single `travel_planner/` package. **Behaviour
through both front ends is unchanged** — same endpoints, same payloads, same REPL commands — and `python main.py`
and `uvicorn api:app` still work, so the Postman collection needed no edits.

### Structural changes

| Before | After | Why |
| --- | --- | --- |
| `supervisor.py` | `travel_planner/agents/supervisor.py` | Agents live together |
| `subagents/*.py` | `travel_planner/agents/*.py` | Specialists sit beside the supervisor that calls them |
| `tools/mock_data.py` | `travel_planner/mock_data.py` | It was data, not tools — the real tools are in the agents |
| prompts inside each agent | `travel_planner/prompts.py` | Tune behaviour without touching wiring |
| config scattered in `api.py` | `travel_planner/config.py` | One module reads the environment |
| schemas + state + routes in `api.py` | `schemas.py` · `service.py` · `api.py` | Routes became pure translation |
| `main.py` held the REPL | `travel_planner/cli.py` | Entry points are now 6 and 13 lines |

### Behavioural fixes

| Fix | Detail |
| --- | --- |
| 🔑 **`.env` loads for the CLI too** | `config.py` loads it on import. Previously `python main.py` died with `Missing credentials` unless you exported the key |
| 🎛️ **`TRAVEL_PLANNER_MODEL` reaches the CLI** | The model was hard-coded in `main.py`, so the env var only affected the API |
| 🧠 **No more global agent cache** | `build_supervisor_tools()` closes over its specialists. The old module-level `_agents` could lazily build specialists on the **default** model while the supervisor ran another |
| 🐛 **`get_hotel_recommendation` returned `None`** | Its `return` sat inside `if len(matching_hotels) > 1:`, so a single match returned nothing. *Repro: Paris + luxury + rating* |
| 🐛 **`get_activity_recommendations` listed one activity** | Its `return` sat inside the `for` loop, while the header claimed "TOP 6 ACTIVITIES". Now returns all of them |
| 🖨️ **CLI no longer crashes on redirect** | Forces UTF-8 on stdout; piping the REPL used to raise `UnicodeEncodeError` on the emoji under cp1252 |

### Verified after the refactor

`/health` ok · narrow request routes to one specialist · follow-up with `thread_id` recalls prior turn ·
request without `thread_id` does not · full Tokyo trip calls all four specialists (~40 s) ·
`python main.py` starts clean · missing-key path reports `degraded`.

---

## 📚 Further reading

- [LangChain Multi-Agent Documentation](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [SubAgents Pattern Guide](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents)
- [Personal Assistant Tutorial](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents-personal-assistant)

## 📄 License

MIT — use and modify freely for your own projects.

<div align="center">

---

*Smart Travel Planner · SubAgents pattern demo · LangChain / LangGraph*

</div>

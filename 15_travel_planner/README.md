<div align="center">

# 🌏 Smart Travel Planner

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
| **Only the final text comes back** | A subagent's internal reasoning stays inside it; the supervisor receives just `result["messages"][-1].text`. |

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
| **Source** | [supervisor.py](supervisor.py) |

> *Prompt focus:* "You are a professional travel planning assistant. Coordinate specialists to create comprehensive
> travel plans. Be conversational, make specific recommendations, and consider budget and preferences throughout."

<details>
<summary><b>✈️ Flights Agent</b> — flight search specialist (click to expand)</summary>

| Aspect | Details |
| --- | --- |
| **Domain** | Air travel search and recommendations |
| **Expertise** | Routes, airlines, pricing, layovers, travel times |
| **State** | Stateless (fresh context each call) |
| **Source** | [subagents/flights.py](subagents/flights.py) |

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
| **Source** | [subagents/hotels.py](subagents/hotels.py) |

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
| **Source** | [subagents/activities.py](subagents/activities.py) |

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
| **Source** | [subagents/itinerary.py](subagents/itinerary.py) |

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

```
travel_planner/
│
├── main.py                 🚀 ENTRY POINT — interactive REPL, streams agent steps
├── supervisor.py           🧠 Supervisor agent + the four @tool subagent wrappers
│
├── subagents/              🤖 THE SPECIALISTS (each = prompt + tools + factory fn)
│   ├── __init__.py            exports create_*_agent factories
│   ├── flights.py          ✈️  search_flights · compare_flight_prices
│   ├── hotels.py           🏨 search_hotels · get_hotel_recommendation
│   ├── activities.py       🎯 search_activities · search_restaurants · get_activity_recommendations
│   └── itinerary.py        📅 create_daily_schedule · optimize_route · generate_trip_summary
│
├── tools/
│   ├── __init__.py
│   └── mock_data.py        🗄️ Mock travel data + get_flights/hotels/activities/restaurants()
│
├── api.py                  🌐 HTTP API (FastAPI) — GET /health · POST /plan
│
├── requirements.txt        📦 langchain · langgraph · fastapi · uvicorn · python-dotenv
├── .env.example            🔑 Template for your API key
└── README.md               📖 You are here
```

**Dependency direction** — every arrow points down; nothing points back up:

```mermaid
flowchart LR
    A["main.py<br/><i>REPL + streaming</i>"] --> B["supervisor.py<br/><i>orchestration</i>"]
    B --> C["subagents/__init__.py"]
    C --> D["flights.py"]
    C --> E["hotels.py"]
    C --> F["activities.py"]
    C --> G["itinerary.py"]
    D --> H["tools/mock_data.py"]
    E --> H
    F --> H
    G -.->|"no data dep —<br/>pure formatting"| H

    classDef e fill:#6E56CF,stroke:#4c3a9e,color:#fff
    classDef s fill:#0ea5e9,stroke:#0369a1,color:#fff
    classDef d fill:#fbbf24,stroke:#b45309,color:#1f2937
    class A,B e
    class C,D,E,F,G s
    class H d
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
export OPENAI_API_KEY='sk-...'     # Windows PowerShell: $env:OPENAI_API_KEY='sk-...'

# 4 ── go
python main.py
```

> ⚠️ **About `.env`:** the **HTTP API loads `.env` automatically** (see [section 8](#8--http-api-fastapi)), but
> `main.py` does not — so for the REPL, **export the key in your shell** (step 3). To use `.env` with the CLI too,
> add `from dotenv import load_dotenv; load_dotenv()` at the top of [main.py](main.py).

### Using a different model

Any provider string `init_chat_model` accepts works — edit the call in [main.py](main.py):

```python
supervisor = create_supervisor_agent(
    model_name="anthropic:claude-sonnet-4-5",   # or "openai:gpt-4o", "groq:llama-3.3-70b", ...
    use_memory=True,
)
```

Then install that provider package (e.g. `pip install langchain-anthropic`) and export its key.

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

The REPL is one front end; [api.py](api.py) is another. It wraps the **same** supervisor and specialists in
HTTP so you can test the project's output from a browser, a script or another service.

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
| `tools_used` | Which specialists the supervisor chose, in order — the routing decision, made visible |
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
as long as four agent calls plus synthesis.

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

Unlike `main.py`, the API **does** load `.env` — see [.env.example](.env.example).

### Design notes

| Choice | Why |
| --- | --- |
| **Agents built once at startup** | A FastAPI `lifespan` builds the supervisor and specialists a single time; requests share them instead of paying initialization per call |
| **`def`, not `async def`** | Agent calls block. Plain `def` makes FastAPI run them in a worker thread, so one slow plan doesn't stall the event loop |
| **Degrade, don't crash** | A missing key leaves the app running and reportable through `/health`, rather than killing the process at boot |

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
# supervisor.py — the supervisor's "tools" ARE the subagents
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
@tool
def search_flights(request: str) -> str:
    """Search for flights to a destination.

    Pass full context: destination, dates, budget, preferences.
    Example: "Find flights to Tokyo, budget $800, prefer direct"
    """
    agents = get_agents()
    result = agents["flights_agent"].invoke({
        "messages": [{"role": "user", "content": request}]
    })
    return result["messages"][-1].text   # ← final text only, no inner reasoning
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
| **Instantiation** | Lazy, via `get_agents()` | Agents are built once and cached in a module-level `_agents` |

### API reference used

| Component | Import |
| --- | --- |
| Create an agent | `from langchain.agents import create_agent` |
| Define a tool | `from langchain.tools import tool` |
| Initialize a model | `from langchain.chat_models import init_chat_model` |
| Conversation memory | `from langgraph.checkpoint.memory import InMemorySaver` |

### Memory & threads

Memory is keyed by `thread_id`. [main.py](main.py) generates a UUID per conversation and passes it on every call:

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

Today every tool reads from in-memory dictionaries in [tools/mock_data.py](tools/mock_data.py), looked up by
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

Say you want a **💱 Budget Agent** that handles currency conversion and cost tracking.

**Step 1 — create the specialist** → `subagents/budget.py`

```python
from langchain.agents import create_agent
from langchain.tools import tool


@tool
def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    """Convert an amount between two currencies."""
    ...


BUDGET_AGENT_PROMPT = """You are a travel budget specialist. ..."""


def create_budget_agent(model):
    return create_agent(
        model,
        tools=[convert_currency],
        system_prompt=BUDGET_AGENT_PROMPT,
    )
```

**Step 2 — export it** → add to `subagents/__init__.py`

```python
from .budget import create_budget_agent
```

**Step 3 — wrap and register it** → in [supervisor.py](supervisor.py)

```python
# a) build it inside initialize_agents()
"budget_agent": create_budget_agent(model),

# b) wrap it as a tool
@tool
def manage_budget(request: str) -> str:
    """Convert currencies and track trip costs against a budget.

    Example: "Convert $3000 to JPY and break it down across 5 days"
    """
    agents = get_agents()
    result = agents["budget_agent"].invoke({
        "messages": [{"role": "user", "content": request}]
    })
    return result["messages"][-1].text

# c) register it with the supervisor
tools=[search_flights, search_hotels, search_activities, create_itinerary, manage_budget]
```

**Step 4 (don't skip)** — mention the new capability in `SUPERVISOR_PROMPT` so the supervisor knows it exists.

### Other natural extensions

| Idea | Where to start |
| --- | --- |
| 🌐 Real travel APIs | Replace the `get_*()` bodies in [tools/mock_data.py](tools/mock_data.py) |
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
| 💾 **Memory** | `InMemorySaver` is process-local — conversations vanish on exit |
| 🗺️ **Route optimization** | `optimize_route` returns Tokyo-specific hard-coded advice rather than real geo analysis |
| 🔑 **Config** | The API loads `.env`; `main.py` does not — export keys in your shell for the REPL |
| 🧵 **Concurrency** | Subagents are invoked synchronously, one after another |
| 🌐 **API scope** | `api.py` has no auth, rate limiting or CORS configuration — fine locally, not for public deployment |
| 🧪 **Tests** | None yet |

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

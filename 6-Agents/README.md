# Tools, agents and multi-agent systems

Code for Chapters 6, 7 and 8 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY` in the root `.env`. Optional: `OPENWEATHER_API_KEY` for live weather and `TAVILY_API_KEY` for web search; without them the tools return a polite "not available". `00c`, `00g`, `06` and `12` need no key.

| File | What it shows |
|---|---|
| [`00_celsius_tool_minimal.py`](00_celsius_tool_minimal.py) | The smallest complete tool call. |
| [`00c_tool_contract.py`](00c_tool_contract.py) | The JSON contract the model sees for get_weather. |
| [`00d_round_trip_by_hand.py`](00d_round_trip_by_hand.py) | One tool round trip, done by hand. |
| [`00e_one_round_graph.py`](00e_one_round_graph.py) | One round of tools in a graph. |
| [`00f_tool_call_ids.py`](00f_tool_call_ids.py) | Parallel tool calls, paired with their results by id. |
| [`00g_tool_errors.py`](00g_tool_errors.py) | Three kinds of tool trouble and who handles each. |
| [`00_tool_calling_agent_simple.py`](00_tool_calling_agent_simple.py) | An agent loop built by hand. |
| [`01_tool_calling_agent.py`](01_tool_calling_agent.py) | The agent loop from prebuilt parts. |
| [`02_tool_calling_agent_command.py`](02_tool_calling_agent_command.py) | The agent loop routed with Command. |
| [`03_prebuilt_react_agent.py`](03_prebuilt_react_agent.py) | The whole agent loop in one create_agent call. |
| [`04_rag_as_tool.py`](04_rag_as_tool.py) | An agent that decides when to search the docs. |
| [`06_command_basics.py`](06_command_basics.py) | Command routes and updates in one return (an extra, not printed in the book). |
| [`07_agent_call_limits.py`](07_agent_call_limits.py) | Two built-in limits on a runaway create_agent agent. |
| [`09_two_agents_direct.py`](09_two_agents_direct.py) | Two agents connected by a Python variable. |
| [`10_two_agents_with_state.py`](10_two_agents_with_state.py) | The same two agents as nodes of an outer graph. |
| [`11_parallel_subgraphs.py`](11_parallel_subgraphs.py) | One question, two agents in parallel, one combiner. |
| [`11b_subagents.py`](11b_subagents.py) | A main agent whose two tools are the weather agent and the budget agent. |
| [`12_subgraph_shared_keys.py`](12_subgraph_shared_keys.py) | A compiled subgraph passed straight to add_node, sharing keys with its parent. |
| [`13_supervisor.py`](13_supervisor.py) | A supervisor that picks the next specialist and checks each report. |

Run any of them from the repository root, for example:

```bash
python "6-Agents/00_celsius_tool_minimal.py"
```

Helper modules imported by the scripts: `weather_tools.py` (the weather assistant's tools), `doc_tools.py` (the HR handbook search tool), `trip_tools.py` and `trip_data.json` (the trip agents' tools and data). `08-notify-agent/` is the agent that sends real messages; see [its README](08-notify-agent/README.md). `diagrams/` holds graph pictures saved by the scripts.

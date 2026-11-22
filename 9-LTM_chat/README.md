# A chatbot that remembers you

Code for Chapter 12 (Capstone I) of *Building AI Agents with LangGraph*: a Streamlit chatbot with short-term memory (a checkpointer) and long-term memory (a store), and a panel that shows what it remembers.

**Needs:** `OPENAI_API_KEY`, in `.env` here or in the repository's top-level `.env`.

```text
app.py                          the Streamlit UI
ltm_chat/config.py              settings from .env, and the chat models
ltm_chat/prompts.py             the two prompts: one answers, one updates the profile
ltm_chat/memory.py              the store and its get/save/clear helpers
ltm_chat/graph.py               the two nodes: chat -> update_memory
ltm_chat/service.py             MemoryChatService, the one class the UI talks to
check_memory_crosses_threads.py proves memory crosses conversations, no API key
```

From this folder:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then paste your key (skip if the top-level .env has it)
streamlit run app.py
```

## Settings

All optional except the key. A variable set in your shell wins, then this folder's `.env`, then the top-level one.

| Variable | Default | What it does |
|---|---|---|
| `OPENAI_API_KEY` | — | required |
| `OPENAI_BASE_URL` | — | any OpenAI-compatible server (Ollama, OpenRouter, vLLM) |
| `LTM_CHAT_MODEL` | `gpt-4o-mini` | the model that answers you |
| `LTM_MEMORY_MODEL` | same as above | the model that updates the profile |
| `LTM_CHAT_TEMPERATURE` | `0.7` | creativity of the answers |
| `LTM_BACKEND` | `sqlite` | `sqlite` keeps memory on disk, `memory` forgets on exit |
| `LTM_DATA_DIR` | `./data` | where the SQLite files go |

Exercise solutions are in [`Exercise-Solutions/12-ltm-chat/`](../Exercise-Solutions/12-ltm-chat/).

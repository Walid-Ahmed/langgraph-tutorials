# Chat history in state

Code for Chapter 3 of *Building AI Agents with LangGraph*. The book explains each program; this page lists them and how to run them.

**Needs:** `OPENAI_API_KEY` in the root `.env` (not for `06_extend_messages_state.py`).

| File | What it shows |
|---|---|
| [`04_simple_chatbot.py`](04_simple_chatbot.py) | A one-node chatbot with a hand-written ChatState. |
| [`05_chatbot_messages_state.py`](05_chatbot_messages_state.py) | The same chatbot on MessagesState, run for two turns. |
| [`06_extend_messages_state.py`](06_extend_messages_state.py) | MessagesState plus fields of your own. |

Run any of them from the repository root, for example:

```bash
python "3_LLM_Messages/04_simple_chatbot.py"
```

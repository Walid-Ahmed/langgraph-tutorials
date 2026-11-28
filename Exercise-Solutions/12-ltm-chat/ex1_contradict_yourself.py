# ex1_contradict_yourself.py: Exercise 12.1, state facts, contradict one, then compare every saved profile version.
# For each version it prints the lines the rewrite kept, added and dropped: a dropped line you never contradicted is a lost fact.
# Uses the real models when OPENAI_API_KEY is set (environment, 9-LTM_chat/.env or the repo's .env), scripted ones otherwise. Run from the repo root:
#   python Exercise-Solutions/12-ltm-chat/ex1_contradict_yourself.py

from scripted import ScriptedModel  # first: puts 9-LTM_chat/ on the import path

from ltm_chat import MemoryChatService, load_settings, new_thread_id  # noqa: E402

PROFILE_V1 = "- Name: Sam\n- Location: Cairo\n- Language: Python\n- Project: a budgeting app"
PROFILE_V2 = "- Name: Sam\n- Location: Cairo\n- Language: Go\n- Project: a budgeting app"

settings = load_settings()
if settings.api_key:
    service = MemoryChatService.from_settings(settings)
    print("Models:", settings.chat_model, "(real)\n")
else:
    chat_model = ScriptedModel(replies=[
        "Nice to meet you, Sam!",
        "Pick names that say what the value is, Sam.",
        "Got it, Sam: Go from now on.",
    ])
    # Turn 2 states nothing new, so the memory model answers NO_UPDATE.
    memory_model = ScriptedModel(replies=[PROFILE_V1, "NO_UPDATE", PROFILE_V2])
    service = MemoryChatService.from_settings(
        settings, chat_model=chat_model, memory_model=memory_model
    )
    print("Models: scripted (no OPENAI_API_KEY)\n")

user_messages = [
    "Hi, I'm Sam. I live in Cairo, I work in Python, and I'm building a budgeting app.",
    "Any tips for naming variables?",
    "Actually, I use Go now, not Python.",
]
user_id = "sam"
thread_id = new_thread_id()

for text in user_messages:
    turn = service.chat(user_id, thread_id, text)
    print(f"> {text}\n  memory_updated: {turn.memory_updated}")

# The History tab reads the same namespace: ("memory_history", user_id).
history = service.get_history(user_id)
previous_lines: list[str] = []
for number, version in enumerate(history, start=1):
    lines = version.text.splitlines()
    kept = [line for line in lines if line in previous_lines]
    added = [line for line in lines if line not in previous_lines]
    dropped = [line for line in previous_lines if line not in lines]
    print(f"\nVersion {number}:\n{version.text}")
    print(f"  kept {len(kept)}, added {added}, dropped {dropped}")
    previous_lines = lines

service.close()

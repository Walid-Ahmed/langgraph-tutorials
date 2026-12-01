# ex2_two_users.py: Exercise 12.2, two users share one app and never see each other's profile.
# Sam and Lina introduce themselves, then Sam comes back in a new conversation; the script checks what his prompt carried.
# No API key: scripted models, everything in RAM. Run from the repo root:
#   python Exercise-Solutions/12-ltm-chat/ex2_two_users.py

from scripted import ScriptedModel  # first: puts 9-LTM_chat/ on the import path

from ltm_chat import MemoryChatService, load_settings, memory, new_thread_id  # noqa: E402

SAM = "- Name: Sam\n- Project: TaskManager (Java)"
LINA = "- Name: Lina\n- Role: Data analyst\n- Tools: R"

chat_model = ScriptedModel(replies=[
    "Hi Sam!",
    "Hi Lina!",
    "You're Sam, and you're building TaskManager in Java.",
])
# Calls arrive in turn order: Sam, Lina, then Sam again with nothing new.
memory_model = ScriptedModel(replies=[SAM, LINA, "NO_UPDATE"])
service = MemoryChatService.from_settings(
    load_settings(), chat_model=chat_model, memory_model=memory_model
)

service.chat("sam", new_thread_id(), "I'm Sam, I build TaskManager in Java.")
service.chat("lina", new_thread_id(), "I'm Lina, a data analyst who works in R.")
turn = service.chat("sam", new_thread_id(), "What do you know about me?")

for user_id in service.list_users():
    print(f"{user_id}: namespace {memory.profile_ns(user_id)}, "
          f"{len(service.list_threads(user_id))} thread(s)")
    print("  " + service.get_profile(user_id).text.replace("\n", "\n  "))

sam_prompt = chat_model.seen[2]   # the system prompt of Sam's second conversation
print("\nSam's reply:", turn.reply)
print("Sam's prompt has Sam's profile :", SAM in sam_prompt)
print("Sam's prompt has Lina's profile:", "Lina" in sam_prompt)
service.close()

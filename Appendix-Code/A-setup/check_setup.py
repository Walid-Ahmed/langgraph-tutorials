# check_setup.py: check that your environment is ready for the book (Appendix A, Listing A.1).
# Prints your Python version, compares installed libraries with requirements.txt,
# says which API keys are set (never their values), and runs a one-node graph.
# No API key needed. Run from the repository root, inside your virtual environment:
#   python "Appendix-Code/A-setup/check_setup.py"

import os
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

REPO_ROOT = Path(__file__).resolve().parents[2]  # Appendix-Code/A-setup/ -> repo root
load_dotenv(REPO_ROOT / ".env")  # copies the keys in .env into os.environ

# 1. Python itself. LangGraph and the book's type hints need 3.10 or newer.
python_version = sys.version.split()[0]
python_ok = sys.version_info >= (3, 10)
print(f"Python {python_version}: {'OK' if python_ok else 'too old, install 3.10 or newer'}")

# 2. Every library pinned in requirements.txt, compared with what is installed.
print("\nLibraries (pinned -> installed):")
requirements_file = REPO_ROOT / "requirements.txt"
mismatches = 0
for line in requirements_file.read_text().splitlines():
    if "==" not in line:
        continue  # skip blank lines and comments
    name, pinned = line.split("==")
    name = name.split("[")[0].strip()  # "psycopg[binary,pool]" -> "psycopg"
    try:
        installed = version(name)
    except PackageNotFoundError:
        installed = "missing"
    status = "OK" if installed == pinned.strip() else "<- differs"
    if status != "OK":
        mismatches += 1
    print(f"  {name:<30} {pinned.strip():<10} -> {installed:<10} {status}")

# 3. Keys: say whether each is set, never print the value itself.
print("\nKeys (from .env or your shell):")
keys = {
    "OPENAI_API_KEY": "needed from Chapter 3 on",
    "LANGSMITH_API_KEY": "Chapters 13 and 14",
    "TAVILY_API_KEY": "optional: live web search in the agent chapters",
    "OPENWEATHER_API_KEY": "optional: live weather in the agent chapters",
    "SERPER_API_KEY": "optional: web search in Chapter 13's research assistant",
    "DB_URI": "optional: PostgreSQL examples, Appendix F",
}
for key_name, needed_for in keys.items():
    is_set = "set" if os.getenv(key_name) else "not set"
    print(f"  {key_name:<20} {is_set:<8} ({needed_for})")

# 4. A one-node graph: proves LangGraph compiles and runs.

class CheckState(TypedDict):
    message: str


def say_ready(state: CheckState) -> dict:
    return {"message": state["message"] + " LangGraph runs."}


builder = StateGraph(CheckState)
builder.add_node("say_ready", say_ready)
builder.add_edge(START, "say_ready")
builder.add_edge("say_ready", END)
graph = builder.compile()

initial_state = {"message": "Setup check:"}
result = graph.invoke(initial_state)
print("\n" + result["message"])

if mismatches:
    print(f"{mismatches} libraries differ from requirements.txt; "
          "run: pip install -r requirements.txt")

# Appendix A — Environment Setup


Every chapter in this book gives you a one-line setup and points here for the rest. This appendix is the rest. You'll check your Python, get the companion repository, make a virtual environment, install the exact library versions the book was tested with, add your API keys, and run one small program that tells you whether all of it worked. Plan on about fifteen minutes, once. After that, every program in the book runs with a single command.

You don't have to read it in order. If you already have Python 3.10 or newer and a virtual environment you like, skip to §A.4 for the pinned versions and §A.5 for the keys. If something breaks later, §A.8 lists the errors readers hit most often and what each one means.

---

## A.1 What you need before you start

You need three things on your computer: **Python 3.10 or newer**, a **terminal**, and **git**. LangGraph itself requires Python 3.10, and the book's type hints (`list[str]`, `str | None`) use syntax that older versions reject. An OpenAI account comes later, in Chapter 3, and nothing before that needs a key or a network connection.

Open a terminal (Terminal on macOS, PowerShell on Windows, any shell on Linux) and ask Python for its version:

```bash
python3 --version        # macOS and Linux
py --version             # Windows: the Python launcher
```

If it prints `Python 3.10.x` or anything higher, you're set. If the command isn't found, or the version is older, install a current Python:

| System | How to install Python |
|---|---|
| macOS | The installer from python.org, or `brew install python@3.12` with Homebrew |
| Windows | The installer from python.org. Tick **Add python.exe to PATH** on the first screen |
| Ubuntu / Debian | `sudo apt install python3 python3-venv python3-pip` |
| Fedora | `sudo dnf install python3` |

Check git the same way with `git --version`. If it's missing, macOS offers to install it the first time you type `git`, Windows users can get it from git-scm.com, and Linux users can install the `git` package. (If you'd rather not use git at all, §A.2 has a download option.)

> **Note — which command is "python"?** On macOS and Linux the command is usually `python3`; on Windows it's `py` or `python`. Once your virtual environment is active (§A.3), plain `python` works everywhere and always means the right one. That's why the book's run commands just say `python`.

---

## A.2 The companion repository

Every listing in the book is a trimmed copy of a complete program in the companion repository, and its caption names the exact file. Get the whole repository once and keep it open beside the book:

```bash
git clone https://github.com/Walid-Ahmed/langgraph-tutorials.git
cd langgraph-tutorials
```

Without git, open github.com/Walid-Ahmed/langgraph-tutorials in a browser, choose **Code → Download ZIP**, and unzip it. You'll miss out on `git pull`, which is the easy way to get fixes later, but everything runs the same.

The folder numbers follow the order the tutorials were written, not the book's chapter numbers, so here is the map:

| Chapter | Folder |
|---|---|
| 1–2 | `1-Langgraph basics/` (Listing 1.1 is `hello_langgraph.py`) |
| 3 | `2-Reducer/` and `3_LLM_Messages/` |
| 4 | `4-Conditional Edges/` |
| 5 | `5-Workflows/` |
| 6–8 | `6-Agents/` |
| 9 | `7-Checkpointing/` |
| 10–11 | `8-Long-Term-Memory/` |
| 12 | `9-LTM_chat/` |
| 13 | `10-observability/` |
| 14 | `9-Agentic-RAG/` and `12-Evaluation/` |
| 15 | `11-Guardrails/` |
| 16 | `13-Agent-Server/` |
| Appendices A, C, D, E | `Appendix-Code/` |
| Appendix F | `13-Postgres-Setup/` |
| Exercise solutions (Appendix B) | `Exercise-Solutions/` |

The repository's `README.md` has the same table with links, and `Appendices/` holds the online copy of these appendices. One more file at the top level is worth knowing now: `util.py`, the small `plot_graph` helper from Chapter 2 that prints a graph's Mermaid text and saves its picture.

---

## A.3 Virtual environments

A **virtual environment** is a private folder of Python libraries for one project. Without one, `pip install` puts libraries into the Python that the whole computer shares, and the book's pinned versions can clash with whatever another project needs. With one, the book gets its own copies, and deleting the folder undoes everything.

Make one inside the repository folder. The name `.venv` is a common convention, and the repository's `.gitignore` already leaves it out of git:

```bash
# macOS and Linux
python3 -m venv .venv
source .venv/bin/activate
```

```powershell
# Windows (PowerShell)
py -m venv .venv
.venv\Scripts\Activate.ps1
```

The first line creates the folder; the second **activates** it for this terminal window. You can tell it worked because your prompt now starts with `(.venv)`, and `python --version` answers with the Python you made it from. Activation lasts until you close the terminal or type `deactivate`, so activate it again each time you open a new terminal to work on the book.

On Windows, PowerShell may refuse to run `Activate.ps1` with a message about execution policies. Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again, or use the Command Prompt instead, where the command is `.venv\Scripts\activate.bat`.

If you use an editor such as VS Code or PyCharm, point it at the same environment (in VS Code, **Python: Select Interpreter** and pick the one inside `.venv`), so its Run button and the terminal agree on which libraries exist.

---

## A.4 Installing the pinned versions

With the environment active, install everything the book uses in one command:

```bash
pip install -r requirements.txt
```

`requirements.txt` is a plain text file with one library per line, and every line **pins** an exact version with `==`, such as `langgraph==1.2.6`. Pinning matters for a book. LangGraph and LangChain move fast, and an import that works today can be renamed in a later release. With the pins, you get the versions every listing was written and run against, so the output you see matches the output printed in the book. These are the ones that matter most:

| Library | Version | What it's for |
|---|---|---|
| langgraph | 1.2.6 | Graphs, state, checkpointers, the Store |
| langchain | 1.3.11 | `create_agent`, middleware, chat model helpers |
| langchain-openai | 1.3.3 | `ChatOpenAI`, `OpenAIEmbeddings` |
| langmem | 0.0.30 | Memory tools in Chapter 11 |
| langsmith | 0.16.6 | Tracing and evaluation, Chapters 13 and 14 |
| pydantic | 2.13.4 | Structured output and data models (Appendix D) |
| langgraph-checkpoint-postgres | 3.1.0 | `PostgresSaver` and `PostgresStore` (Appendix F) |
| python-dotenv | 1.2.2 | Reads your `.env` file |

The install takes a few minutes the first time. A handful of projects carry their own extras, and their chapters tell you when to install them:

| Where | Extra install | Adds |
|---|---|---|
| `9-LTM_chat/` (Chapter 12) | `pip install -r requirements.txt` inside that folder | Streamlit and the SQLite checkpointer and Store |
| `10-observability/` (Chapter 13) | `pip install -r requirements.txt` inside that folder | `langgraph-cli` for Chapter 13's research assistant. It pins a few versions of its own (LangGraph 1.2.8, Streamlit 1.59), so a separate virtual environment avoids surprises |
| `13-Agent-Server/pending-command-demo/` (Chapter 16) | `python -m pip install -e ".[backend]"` | LangGraph Server, FastAPI, uvicorn. This project pins its own, slightly newer LangGraph (1.2.16), so give it a virtual environment of its own |
| `Appendix-Code/E-fastapi/` (Appendix E) | `pip install -r "Appendix-Code/E-fastapi/requirements.txt"` | FastAPI and uvicorn |

**Newer versions later.** You'll eventually want the latest releases. When you do, upgrade in a *second* virtual environment, run a few chapters' programs there, and keep the pinned one until you're happy. `pip list --outdated` shows what has moved. If something breaks, such as a renamed import, look at the companion repository first: its programs are kept up to date, and a `git pull` often fixes it.

---

## A.5 API keys and the `.env` file

From Chapter 3 on, the examples call a real language model through the OpenAI API, so they need an **API key**: a long secret string that tells OpenAI who to bill. Create one at platform.openai.com under **API keys**, and add a small amount of credit to the account. Model calls cost money, but the book's examples use a small, cheap model (`gpt-4o-mini`), and running every example in the book costs far less than the book did.

Keys don't belong in code. A key pasted into a script ends up in a commit, a screenshot or a shared notebook sooner or later, and anyone who finds it can spend your credit. The book keeps keys in a file called `.env` in the repository root, one `NAME=value` per line. The repository ships a template, so copy it and fill in what you have:

```bash
cp .env.example .env          # Windows: copy .env.example .env
```

```text
OPENAI_API_KEY=sk-...your key...
```

The repository's `.gitignore` lists `.env`, so git never commits it. The template also lists every other key the book uses, commented out until you need it:

| Key | Where you need it |
|---|---|
| `OPENAI_API_KEY` | Chapter 3 onward |
| `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | Chapter 13 (tracing) and Chapter 14 (evaluation) |
| `TAVILY_API_KEY`, `OPENWEATHER_API_KEY` | Optional: live web search and weather tools in the agent chapters |
| `SERPER_API_KEY` | Optional: web search in Chapter 13's research assistant |
| `DB_URI` | Optional: the PostgreSQL examples. Appendix F builds this connection string |

**How a script finds the key.** A file called `.env` is nothing special to Python. What reads it is one line near the top of most scripts:

```python
from dotenv import load_dotenv

load_dotenv()  # copies each NAME=value line in .env into the environment
```

`load_dotenv()` comes from the `python-dotenv` library. It starts in the folder that holds the script and walks up through the parent folders until it finds a `.env`, so a script anywhere in the repository finds the one in the root. (In a Jupyter notebook it starts from the folder you opened the notebook in.) It copies each line into the process's **environment variables**, the same place a shell `export` puts things. Libraries then read the environment: `ChatOpenAI` looks for `OPENAI_API_KEY` there, which is why no listing ever passes the key by hand. Two consequences are worth knowing. First, `.env` is only a convenience, so `export OPENAI_API_KEY=sk-...` in your terminal (`$env:OPENAI_API_KEY="sk-..."` in PowerShell) works just as well. Second, a variable already set in your shell wins, because `load_dotenv()` doesn't overwrite existing values unless you pass `override=True`. If a script keeps using an old key after you edit `.env`, an old `export` is the usual reason.

Figure A.1 follows the key from the file to the model.

![The key travels from the .env file, through load_dotenv(), into the process's environment variables, where ChatOpenAI() reads it and sends it to OpenAI. A dashed path shows a shell export putting the key straight into the environment.](figures/appendix-a/fig-a-1-key-path.png)

**Figure A.1** — *How your API key reaches the model. `load_dotenv()` is only one way into the environment; an `export` in your shell is another, and it wins.*

The walk upward explains the one folder that differs: Chapter 13's tracing examples in `10-observability/` find their own `10-observability/.env` before they reach the root one, and that folder's README says which keys go there.

---

## A.6 Checking the whole setup

Before you start Chapter 1, it's worth knowing that everything is in place. The companion repository has a small program that checks it all at once: your Python version, every pinned library, which keys are set, and whether LangGraph can build and run a graph. It needs no API key and never prints a key's value.

**Listing A.1** — *Check that the environment is ready for the book. (Repo: `Appendix-Code/A-setup/check_setup.py`.)*
```python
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
```

Run it from the repository root with your environment active:

```bash
python "Appendix-Code/A-setup/check_setup.py"
```

**Output** (from a fresh environment with no `.env` yet, so every key reads "not set"; yours will say "set" for the keys you added):
```text
Python 3.13.18: OK

Libraries (pinned -> installed):
  langgraph                      1.2.6      -> 1.2.6      OK
  langchain                      1.3.11     -> 1.3.11     OK
  langmem                        0.0.30     -> 0.0.30     OK
  numpy                          2.2.6      -> 2.2.6      OK
  langgraph-checkpoint-postgres  3.1.0      -> 3.1.0      OK
  psycopg                        3.3.4      -> 3.3.4      OK
  langchain-openai               1.3.3      -> 1.3.3      OK
  langchain-community            0.4.2      -> 0.4.2      OK
  langchain-text-splitters       1.1.2      -> 1.1.2      OK
  langsmith                      0.16.6     -> 0.16.6     OK
  faiss-cpu                      1.14.3     -> 1.14.3     OK
  python-dotenv                  1.2.2      -> 1.2.2      OK
  langchain-tavily               0.2.18     -> 0.2.18     OK
  requests                       2.34.2     -> 2.34.2     OK
  openai                         2.44.0     -> 2.44.0     OK
  pydantic                       2.13.4     -> 2.13.4     OK
  chromadb                       1.5.9      -> 1.5.9      OK
  pypdf                          6.21.4     -> 6.21.4     OK
  streamlit                      1.66.1     -> 1.66.1     OK

Keys (from .env or your shell):
  OPENAI_API_KEY       not set  (needed from Chapter 3 on)
  LANGSMITH_API_KEY    not set  (Chapters 13 and 14)
  TAVILY_API_KEY       not set  (optional: live web search in the agent chapters)
  OPENWEATHER_API_KEY  not set  (optional: live weather in the agent chapters)
  SERPER_API_KEY       not set  (optional: web search in Chapter 13's research assistant)
  DB_URI               not set  (optional: PostgreSQL examples, Appendix F)

Setup check: LangGraph runs.
```

The program has four parts, one per comment. Step 1 reads `sys.version_info`, a tuple such as `(3, 12, 4, ...)`, and compares it with `(3, 10)`. Step 2 opens `requirements.txt`, splits each `name==version` line, and asks `importlib.metadata.version()` (part of Python's standard library) which version is really installed. A `<- differs` or `missing` there means the install in §A.4 didn't happen in *this* environment. Step 3 only checks whether each key exists in the environment after `load_dotenv()`, so it's safe to share the output when you ask for help. Step 4 is the smallest graph in the book, one node that adds a sentence to the state. If the last line prints, LangGraph imports, compiles and runs.

---

## A.7 Running the examples

Every run command in the book assumes you are in the **repository root** with the virtual environment active, and it names the file with its folder:

```bash
python "1-Langgraph basics/hello_langgraph.py"
```

The quotes matter: several folder names contain spaces, and without quotes the shell splits the path in two. On Windows, forward slashes work in these commands too. Running from the root also matters, because many programs open data files by a path relative to the repository (`5-Workflows/data/...`) or relative to the script, and say so in their header comment. Every program's header comment gives its exact run command, so when in doubt, open the file and copy it.

Most programs simply print their results. A few kinds behave differently, and the chapter that uses each one walks you through it:

| Kind of program | How you start it | What you'll see |
|---|---|---|
| Plain script (most of the book) | `python "folder/file.py"` | Printed output, then the program ends |
| Graph picture | Scripts that call `plot_graph(app)` from `util.py` | Mermaid text, then `graph.png` saved next to where you ran it. Drawing the PNG calls the free mermaid.ink service, so offline you get a one-line note instead and the program carries on |
| Streamlit app (Chapters 12 and 14) | `streamlit run app.py` from the project's folder | A chat page opens in your browser. Stop it with **Ctrl+C** |
| Web service (Chapter 16, Appendix E) | `uvicorn ...` or `langgraph dev` | The terminal stays busy serving requests; call it from a second terminal with `curl` or open `/docs` in a browser. **Ctrl+C** stops it |

Language models rarely give the same words twice, so your model output will differ from the book's. What should match is the *shape*: which nodes ran, which tool was called, which fields came back.

---

## A.8 When something goes wrong

Almost every setup problem shows up as one of a few error messages. Find yours below; under each is what it means and how to fix it.

- `ModuleNotFoundError: No module named 'langgraph'`  
  The libraries are installed in a different Python from the one running the script, usually because the virtual environment isn't active. **Fix:** Activate it (§A.3), then run `pip install -r requirements.txt` again if needed.
- `openai.OpenAIError: Missing credentials. Please pass an api_key ... or set the OPENAI_API_KEY ... environment variable.`  
  No key reached the program. **Fix:** Check that the file is in the repository root and named exactly `.env` (Windows may hide a `.txt` ending), and that the line reads `OPENAI_API_KEY=...` with no spaces around `=`.
- `openai.AuthenticationError: Error code: 401 ... Incorrect API key provided`  
  A key arrived but OpenAI doesn't accept it. **Fix:** Copy the key again; check for an old `export` in your shell that overrides `.env` (§A.5).
- `openai.RateLimitError: Error code: 429 ... insufficient_quota`  
  The account has no credit left. **Fix:** Add credit on the OpenAI billing page.
- `FileNotFoundError` for a data file  
  The script was run from a different folder than its header comment says. **Fix:** `cd` to the repository root and use the command from the header.
- `ImportError: cannot import name ...`  
  A library version differs from the pinned one. **Fix:** Run Listing A.1; reinstall with `pip install -r requirements.txt`.
- `SSL: CERTIFICATE_VERIFY_FAILED`  
  A company network or proxy inspects HTTPS traffic. **Fix:** Ask your IT team for their certificate bundle and point `SSL_CERT_FILE` at it, or try from another network.
- `Activate.ps1 cannot be loaded because running scripts is disabled`  
  Windows PowerShell's execution policy. **Fix:** `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (§A.3).

If none of these fit, run Listing A.1 and include its output when you ask for help in the companion repository's issues. It answers the first three questions anyone would ask.

---

## A.9 Where this leaves you

You now have the environment the whole book assumes:

- **Python 3.10 or newer**, and the companion repository cloned, with a map from chapters to folders.
- A **virtual environment** that keeps the book's libraries apart from everything else; activate it in each new terminal.
- The **pinned versions** from `requirements.txt`, so your runs match the book's, and a safe way to try newer ones later.
- Your keys in **`.env`**, kept out of git and read by `load_dotenv()` into environment variables, where the libraries look for them.
- **Listing A.1** to check all of it in one run.

Two other appendices cover setup that only some chapters need: **Appendix F** installs PostgreSQL for the durable checkpointer and Store of Chapters 9, 10 and 16, and **Appendix E** introduces FastAPI before Chapter 16 puts a graph behind it. Everything else starts with Chapter 1.

# Appendix F — PostgreSQL for LangGraph: Install, Connect, Verify

> **In this appendix**
> - Why an agent needs a database at all, and the *two* different jobs PostgreSQL does for LangGraph
> - Installing the server on macOS, Windows, and Linux — and confirming it actually runs
> - Installing pgAdmin and pointing it at your server
> - The mental model that makes every later error message readable: **server → database → role**
> - Creating a database and a login role, then a table of your own with `INSERT` / `SELECT` / `UPDATE` / `DELETE`
> - Reading a connection string part by part, and mapping it onto what `PostgresSaver` and `PostgresStore` expect
> - Proving the connection from Python with `psycopg`, and the one-time `.setup()` call
> - The four failures that account for most wasted evenings: port conflicts, authentication, "database does not exist", and connection exhaustion

Chapter 9 ended with a one-line swap: change `MemorySaver` for `PostgresSaver` and your agent's memory survives a restart. Chapter 10 made the same swap for the Store. Both chapters deliberately waved a hand at the part that is not one line — *there has to be a PostgreSQL server, with a database and a role and tables, before either swap does anything but raise an exception.*

This appendix is that part. It is operational rather than conceptual, which is exactly why it lives back here instead of interrupting the ideas. Work through it once, on the machine you actually develop on, and every Postgres-backed example in the book — Chapter 9's durable checkpointer, Chapter 10's durable Store, and the deployed capstone of Chapter 17 — will run. You do not need to read it in order; if you already have a server, skip to F.5.

One reassurance before we start. PostgreSQL has a reputation for being heavy, and it is a genuinely large piece of software. But nothing in this book uses more than a fraction of it: you need a server that stays running, one database, one role that may log in, and the ability to read a connection string. That is a couple of hours of setup once, and then it is invisible.

---

## F.1 What PostgreSQL is actually doing in your agent

It is worth being precise about *why* the database is there, because LangGraph uses PostgreSQL for two unrelated purposes and the names rhyme confusingly.

| | `PostgresSaver` (Chapter 9) | `PostgresStore` (Chapter 10) |
|---|---|---|
| **What it stores** | checkpoints — the state after every step, including the message history and where execution stopped | facts and memories that belong to a *person*, not a conversation |
| **Keyed by** | `thread_id` | a namespace, e.g. `(user_id, "memories")` |
| **Question it answers** | "what was happening in *this* conversation?" | "what do I know about *this user*, across all their conversations?" |
| **Analogy** | the baton, saved at each handoff | the team's notebook, kept between races |

They are separate objects with separate tables, and a real agent usually runs both. Critically, **they can share one database and one connection string** — which is what Figure F.1 shows, and what this appendix sets you up for.

![A compiled graph reaching one PostgreSQL database through two adapters: PostgresSaver writing checkpoint tables and PostgresStore writing store tables, both using the same connection string.](figures/appendix-f/fig-f-1-two-adapters.png)

**Figure F.1** — *Two adapters, one database. `PostgresSaver` and `PostgresStore` do different jobs and own different tables, but they connect through the same URI and each creates its own tables with a one-time `.setup()`. Setting up "a database for LangGraph" once covers both.*

> **Intuition — the relay race, kept overnight.** Everything so far has assumed the race and the notebook live in your Python process's memory: stop the process and both vanish. PostgreSQL is the locker room. The baton handoffs get written down as they happen, and the team notebook goes on a shelf that is still there tomorrow. Nothing about how the race is *run* changes — only where the paperwork lives.

---

## F.2 Installing the server

You are installing three things at once, whichever route you take, and it helps to know their names because error messages use them:

- **The server** (also called the *cluster* or *postmaster*) — the long-running process that owns your data and listens on a port.
- **`psql`** — the command-line client. Small, unglamorous, and the fastest way to find out what is actually true.
- **Client libraries** that `psycopg` may build against.

Pick the row for your machine. Any PostgreSQL from version 14 onward works with everything in this book; take the current stable release unless you have a reason not to.

| Platform | Recommended route | Why |
|---|---|---|
| macOS | **Postgres.app** | A single drag-to-Applications app with a menu-bar switch. Nothing to configure, easy to remove. |
| macOS (Homebrew users) | `brew install postgresql@17` | Fits an existing Homebrew workflow and is scriptable; needs a `PATH` line. |
| Windows | **The EDB installer** from postgresql.org | The standard route, and it bundles pgAdmin so F.4 is already done. |
| Linux (Debian/Ubuntu) | `apt install postgresql` | Distribution packages, a service that starts on boot, sensible defaults. |
| Linux (Fedora/RHEL) | `dnf install postgresql-server` | Same, but the data directory must be initialised by hand. |

### macOS — Postgres.app

Download from `postgresapp.com`, drag it to Applications, open it, and click **Initialize**. You now have a server on port 5432 and a superuser role named after your macOS account.

To get `psql` on your `PATH`, add the app's `bin` directory to your shell profile:

**Listing F.1** — *Putting Postgres.app's command-line tools on the `PATH` (zsh).* *(Repo: `13-Postgres-Setup/README.md`)*
```bash
echo 'export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
psql --version
```

### macOS — Homebrew

**Listing F.2** — *Installing and starting PostgreSQL with Homebrew.* *(Repo: `13-Postgres-Setup/README.md`)*
```bash
brew install postgresql@17
brew services start postgresql@17

# versioned formulae are keg-only, so add them to PATH explicitly
echo 'export PATH="$(brew --prefix)/opt/postgresql@17/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
psql --version
```

Homebrew creates a superuser role named after your macOS username and a database of the same name. That is why `psql` with no arguments often "just works" on a Mac and fails on Linux — a difference worth remembering when you hit F.9.

### Windows

Run the installer from `postgresql.org/download/windows`. Three of its prompts matter:

- **Password for the `postgres` superuser.** Write it down. There is no recovery path that is quicker than reinstalling.
- **Port** — leave it at `5432` unless the installer warns that it is taken (see F.9).
- **Components** — keep **pgAdmin 4** ticked, and you can skip Stack Builder.

The installer registers a Windows service that starts on boot. Afterwards, open **SQL Shell (psql)** from the Start menu; press Enter to accept each default and type the superuser password at the prompt.

### Linux — Debian and Ubuntu

**Listing F.3** — *Installing PostgreSQL on Debian or Ubuntu.* *(Repo: `13-Postgres-Setup/README.md`)*
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
systemctl status postgresql        # should report active
sudo -u postgres psql              # connect as the superuser
```

That `sudo -u postgres` is not decoration. On Linux, local connections default to **peer** authentication: PostgreSQL asks the operating system who you are and requires the database role to have the same name. Becoming the `postgres` OS user is the standard way in before you have made a role of your own. F.9 explains what to do when peer auth gets in your way.

### Linux — Fedora and RHEL

**Listing F.4** — *Installing PostgreSQL on Fedora or RHEL, where the data directory is not created for you.* *(Repo: `13-Postgres-Setup/README.md`)*
```bash
sudo dnf install postgresql-server postgresql-contrib
sudo postgresql-setup --initdb
sudo systemctl enable --now postgresql
sudo -u postgres psql
```

### Confirming it runs

Whatever route you took, one command settles it:

```bash
psql --version
```

```
psql (PostgreSQL) 17.4
```

`psql --version` only proves the *client* exists. To prove the *server* is listening, connect to the always-present `postgres` database over TCP:

```bash
psql -h localhost -p 5432 -U postgres -d postgres -c "SELECT version();"
```

If that prints a version banner, you have a running server and the rest of this appendix is bookkeeping. If it does not, jump to F.9 — the error text will name your problem.

---

## F.3 Server, database, role — the model behind every error message

Almost every confusing PostgreSQL message becomes obvious once you hold three nested ideas apart.

![A PostgreSQL server on localhost:5432 containing the default postgres database and a langgraph_stm database, whose public schema holds the tables; roles sit beside the databases on the server, connected by a GRANT.](figures/appendix-f/fig-f-2-server-db-role.png)

**Figure F.2** — *One server holds many databases; each database holds schemas, which hold tables. Roles are different: they belong to the **server**, not to any one database, which is why creating a role and letting it into a database are two separate steps.*

- A **server** is one installation listening on one port. Everything else lives inside it.
- A **database** is an isolated collection of tables. A connection names exactly one, and you cannot query across two of them in a single connection. This is the unit `langgraph_stm` in our connection string refers to.
- A **schema** is a namespace for tables inside a database. Every database gets one called `public`, and unless you say otherwise your tables land there.
- A **role** is a user or a group — PostgreSQL makes no distinction. Roles live on the *server*, shared by every database on it.

That last point is the one that catches people. Creating a role does not grant it access to anything; letting it into a database is a separate `GRANT`. "Role does not exist" and "permission denied for database" are therefore two different failures with two different fixes.

---

## F.4 pgAdmin — a window into the database

`psql` is faster once you know it, but a graphical client earns its keep when you want to *see* something: whether `.setup()` really created its tables, how many checkpoint rows a chatty thread produced, what a stored memory's JSON actually looks like. **pgAdmin** is the official one, it is free, and on Windows you already have it.

Install it from `pgadmin.org` (macOS and Linux), then connect it to your server:

1. On first launch pgAdmin asks you to set a **master password**. This protects pgAdmin's own saved-credentials file. It is *not* your PostgreSQL password and does not have to match it.
2. In the browser tree on the left, right-click **Servers → Register → Server…**
3. On the **General** tab, give it any name you like — `local` is fine.
4. On the **Connection** tab, fill in the same five facts a connection string carries: **Host** `localhost`, **Port** `5432`, **Maintenance database** `postgres`, **Username** `postgres` (or your macOS username, on Postgres.app and Homebrew), and the password. Tick **Save password** so you are not retyping it.
5. **Save.** The server appears in the tree, and you can expand *Databases → langgraph_stm → Schemas → public → Tables* once F.5 has run.

"Maintenance database" is just the database pgAdmin connects to first in order to ask what other databases exist. `postgres` always exists, which is why it is the default.

> **Note — pgAdmin is optional.** Everything in this appendix can be done with `psql` alone, and the listings are all written that way so they are copy-pasteable and scriptable. Use pgAdmin for looking, `psql` for doing.

---

## F.5 Creating the database and the role

Now make the two things your connection string will name. Connect as a superuser first — `sudo -u postgres psql` on Linux, `psql -U postgres -h localhost` on Windows, or plain `psql` on macOS.

**Listing F.5** — *Creating a login role and a database it owns.* *(Repo: `13-Postgres-Setup/01-create-database.sql`)*
```sql
-- A role that may log in, with a password. LOGIN is what separates a
-- user from a group; without it the role exists but can never connect.
CREATE ROLE langgraph WITH LOGIN PASSWORD 'change-me';

-- A database for the agent, owned by that role.
CREATE DATABASE langgraph_stm OWNER langgraph;
```

```
CREATE ROLE
CREATE DATABASE
```

Two deliberate choices are worth explaining, because copying them blindly is how the next section's permission errors happen.

**Why a separate role rather than `postgres`?** The superuser can drop any database on the server. Your agent needs to write to exactly one. Using a dedicated role means a bug — or a leaked connection string — cannot reach beyond `langgraph_stm`. It costs one extra line.

**Why `OWNER langgraph` rather than a `GRANT` afterwards?** Since PostgreSQL 15, the `public` schema is no longer writable by everyone; a new role can connect to a database and still be unable to create a table in it. Making the role the database's owner sidesteps this cleanly, because the owner inherits full rights over `public`. If you inherit a database you do not own, grant the schema rights explicitly — note that this must be run *inside* the target database, which is what `\c` does:

**Listing F.6** — *The fallback when the role does not own the database.* *(Repo: `13-Postgres-Setup/01-create-database.sql`)*
```sql
\c langgraph_stm
GRANT ALL ON SCHEMA public TO langgraph;
```

Confirm the database exists and then leave the superuser session:

```sql
\l
\q
```

`\l` lists databases; `\q` quits. Both are **psql meta-commands**, not SQL — they start with a backslash, take no semicolon, and mean nothing to `psycopg` or pgAdmin's query tool.

---

## F.6 A table of your own

Before trusting LangGraph to create tables for you, create one by hand. Ten minutes here makes every later "relation does not exist" message legible, and gives you a table you can safely experiment on next to LangGraph's.

Reconnect as the new role — this is also the first real test of the credentials you just made:

```bash
psql -h localhost -p 5432 -U langgraph -d langgraph_stm
```

**Listing F.7** — *A table, and the four statements that do almost everything.* *(Repo: `13-Postgres-Setup/02-crud-demo.sql`)*
```sql
CREATE TABLE notes (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    thread_id   TEXT        NOT NULL,
    body        TEXT        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO notes (thread_id, body)
VALUES ('demo-1', 'The user prefers metric units.');

INSERT INTO notes (thread_id, body) VALUES
    ('demo-1', 'The user is based in Toronto.'),
    ('demo-2', 'Unrelated conversation.');

SELECT id, thread_id, body
FROM notes
WHERE thread_id = 'demo-1'
ORDER BY id;

UPDATE notes
SET body = 'The user prefers metric units and 24-hour time.'
WHERE id = 1;

DELETE FROM notes WHERE thread_id = 'demo-2';

SELECT count(*) FROM notes;
```

Run statement by statement and psql reports what each one did:

```
CREATE TABLE
INSERT 0 1
INSERT 0 2
 id | thread_id |              body
----+-----------+--------------------------------
  1 | demo-1    | The user prefers metric units.
  2 | demo-1    | The user is based in Toronto.
(2 rows)

UPDATE 1
DELETE 1
 count
-------
     2
(1 row)
```

A few things in that output repay attention:

- `INSERT 0 1` and `INSERT 0 2` — the second number is the row count. The first is a legacy OID field that is always `0` now; ignore it.
- `UPDATE 1` and `DELETE 1` are **row counts, not confirmations of intent.** A `WHERE` clause that matches nothing reports `UPDATE 0` and succeeds. A `WHERE` clause you forgot entirely reports `UPDATE 3` and also succeeds. PostgreSQL will not save you from a correct statement that says the wrong thing.
- `GENERATED ALWAYS AS IDENTITY` is the modern spelling of an auto-incrementing key. You will still meet `SERIAL` in older code and it works fine; identity columns are the SQL-standard form and behave better under `GRANT`.
- `TIMESTAMPTZ` stores an instant, not a wall-clock reading. For anything an agent records — when a memory was written, when a checkpoint was taken — you want the version that survives a server changing time zones.

Confirm the table is where you think it is:

```sql
\dt
```

```
        List of relations
 Schema | Name  | Type  |   Owner
--------+-------+-------+-----------
 public | notes | table | langgraph
(1 row)
```

Schema `public`, owner `langgraph` — exactly the two facts Figure F.2 said to keep straight. Drop it when you are done experimenting: `DROP TABLE notes;`.

---

## F.7 Reading a connection string

Everything so far exists to make one string true. A **connection string** (or connection URI) is the single value that travels from your `.env` file into `PostgresSaver`, `PostgresStore`, `psycopg`, and your deployment's secret manager. It answers six questions.

![The connection string postgresql://langgraph:secret@localhost:5432/langgraph_stm broken into six labelled segments: scheme, user/role, password, host, port, database.](figures/appendix-f/fig-f-3-conn-string.png)

**Figure F.3** — *A connection string is six answers in one line. Everything before the `@` is who is connecting; everything after it is what they are connecting to. Every "cannot connect" error is one of these six being wrong.*

| Part | Example | What it answers | Where it came from |
|---|---|---|---|
| scheme | `postgresql://` | which protocol | fixed; `postgres://` is an accepted alias |
| user | `langgraph` | which **role** | `CREATE ROLE` in F.5 |
| password | `secret` | proof of identity | the `PASSWORD` in F.5 |
| host | `localhost` | which machine | your machine, or a cloud hostname |
| port | `5432` | which server on it | chosen at install |
| database | `langgraph_stm` | which database | `CREATE DATABASE` in F.5 |

Options follow a `?`. The one you will see constantly in LangGraph examples is `?sslmode=disable`, which is appropriate for a local server and **wrong for a hosted one** — a managed provider will want `?sslmode=require`.

Putting F.5's choices together gives the string this book uses:

```
postgresql://langgraph:change-me@localhost:5432/langgraph_stm?sslmode=disable
```

PostgreSQL also accepts the older keyword form, which some tools prefer and which is easier to read when a value contains awkward characters:

```
host=localhost port=5432 dbname=langgraph_stm user=langgraph password=change-me
```

> **Note — special characters in passwords.** In the URI form the password is a URL component, so `/`, `@`, `:`, `#` and friends must be percent-encoded. A password of `s/p@ss` is written `s%2Fp%40ss`. Getting this wrong produces a baffling error, because the parser splits the URI at your literal `@` and then reports a host you have never heard of. The keyword form has no such problem, which is a good reason to prefer it for gnarly passwords.

Keep the string in an environment variable rather than in source, in this book and in life:

**Listing F.8** — *The connection string as configuration, not code.* *(Repo: `13-Postgres-Setup/.env.example`)*
```bash
# .env  — never commit this file
DB_URI=postgresql://langgraph:change-me@localhost:5432/langgraph_stm?sslmode=disable
```

```python
import os
from dotenv import load_dotenv

load_dotenv()
DB_URI = os.environ["DB_URI"]
```

Using `os.environ["DB_URI"]` rather than `os.getenv("DB_URI")` is a small deliberate choice: a missing variable fails immediately with a `KeyError` naming the variable, instead of passing `None` into a connection call and failing later with something far less helpful.

---

## F.8 Proving it from Python

LangGraph reaches PostgreSQL through **psycopg** (version 3 — the import is `psycopg`, not `psycopg2`). Install the pieces LangGraph's Postgres backends need:

```bash
pip install -U "psycopg[binary,pool]" langgraph langgraph-checkpoint-postgres
```

`[binary]` pulls in a precompiled libpq so you do not need PostgreSQL's development headers; `[pool]` adds the connection pool used in F.9. `langgraph-checkpoint-postgres` is the separate package that provides both `PostgresSaver` and `PostgresStore` — installing `langgraph` alone is not enough, and forgetting it produces an `ImportError` that looks like a typo.

Now prove the string works *before* handing it to a graph. This is the single most useful debugging habit in this appendix: when a LangGraph program cannot reach the database, run this file first to find out whether the problem is your database or your graph.

**Listing F.9** — *Verifying the connection, and nothing else.* *(Repo: `13-Postgres-Setup/03-verify_connection.py`)*
```python
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
DB_URI = os.environ["DB_URI"]

with psycopg.connect(DB_URI) as conn:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT current_database(), current_user, version();"
        )
        database, user, version = cur.fetchone()

print(f"connected to : {database}")
print(f"as role      : {user}")
print(f"server       : {version.split(',')[0]}")
```

```
connected to : langgraph_stm
as role      : langgraph
server       : PostgreSQL 17.4 (Ubuntu 17.4-1.pgdg22.04+1) on x86_64-pc-linux-gnu
```

Both `with` blocks matter, and they do different things. The outer one closes the connection *and commits* on a clean exit — leave it out and a script that writes will quietly discard its work. The inner one closes the cursor. Reaching for `conn.close()` by hand is how connections leak, which becomes the exhaustion problem in F.9.

### The one-time `.setup()`

LangGraph's Postgres backends do not create their tables on import; you ask for them once with `.setup()`. Run it as a deliberate, separate step — a setup script or a deploy hook — not on every application start.

**Listing F.10** — *Creating the checkpointer and Store tables, once.* *(Repo: `13-Postgres-Setup/04-setup_langgraph_tables.py`)*
```python
import os
from dotenv import load_dotenv
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore

load_dotenv()
DB_URI = os.environ["DB_URI"]

# Both adapters point at the same database and create their own tables.
with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
    checkpointer.setup()
    print("checkpointer tables ready")

with PostgresStore.from_conn_string(DB_URI) as store:
    store.setup()
    print("store tables ready")
```

```
checkpointer tables ready
store tables ready
```

Look at what you just made, either with `\dt` in psql or by expanding *Tables* in pgAdmin. You will see LangGraph's tables sitting in `public` beside the `notes` table you made by hand — the same schema, the same owner, created by the same kind of `CREATE TABLE` you wrote in F.6. There is no magic layer; there is just SQL you did not have to type.

`.setup()` is safe to run again — it creates what is missing and migrates its own schema between LangGraph versions — but it is not free, and running it on every request is a real (if small) production smell. The async variants, for FastAPI in Chapter 16, are `AsyncPostgresSaver` and `AsyncPostgresStore` from `langgraph.checkpoint.postgres.aio` and `langgraph.store.postgres.aio`; they are used with `async with` and `await checkpointer.setup()`.

With the tables in place, Chapter 9's two-process demo (Listings 9.13–9.15) and Chapter 10's Listing 10.5 will run against your machine.

---

## F.9 Four failures, and what they actually mean

Almost every hour lost to PostgreSQL setup goes to one of four problems. Each has a distinctive error message, and the message is more useful than it looks.

### Port conflicts — two servers, one door

**Symptoms.** `could not connect to server: Connection refused`; or, more confusingly, a *successful* connection to a server that does not have your database, so you get `database "langgraph_stm" does not exist` for a database you are certain you created.

**Cause.** Port 5432 is the default for everything, so a second PostgreSQL — a Homebrew install alongside Postgres.app, an old major version left behind by an upgrade, a Docker container from another project — either fails to start or starts on a different port. On Debian and Ubuntu, a second major version installs itself on 5433 automatically.

**Diagnosis.**

```bash
lsof -i :5432                  # macOS / Linux: what is listening
netstat -ano | findstr :5432   # Windows
pg_lsclusters                  # Debian / Ubuntu: every cluster and its port
```

**Fix.** Decide which server you mean, stop the other, and put the port in the connection string explicitly. If you keep two deliberately, name the port every time rather than relying on the default.

### Authentication failures and `pg_hba.conf`

**Symptoms.** `FATAL: Peer authentication failed for user "langgraph"`, or `FATAL: no pg_hba.conf entry for host "127.0.0.1", user "langgraph", database "langgraph_stm", no encryption`.

**Cause.** Before checking any password, PostgreSQL consults `pg_hba.conf` — *host-based authentication* — which maps (connection type, database, user, source address) to a method. The first matching line wins. **Peer** authentication, the Linux default for local socket connections, ignores passwords entirely and requires the OS username and the role name to match. The second message means no line matched at all.

**Diagnosis.**

```sql
SHOW hba_file;
```

Typically `/etc/postgresql/17/main/pg_hba.conf` on Debian and Ubuntu, or inside the data directory elsewhere.

**Fix.** Prefer the one that needs no root: connect over TCP with `-h localhost`, which matches the `host` lines (usually `scram-sha-256`) instead of the `local` peer line. This is exactly why every connection string in this book says `localhost` rather than omitting the host. If you must edit `pg_hba.conf`, change the local line's method to `scram-sha-256` and reload — a reload, not a restart, is enough:

```bash
sudo systemctl reload postgresql
```

### "Database does not exist" errors

**Symptom.** `FATAL: database "langgraph_stm" does not exist`.

**Cause.** In order of likelihood: you created it on a different server (see port conflicts); you are connected to a different server than you think; you typed it differently; or — the sneaky one — you never named a database at all, and PostgreSQL defaulted to one named after your role, which does not exist either.

**Diagnosis.** Ask the server it is connected to, rather than trusting your memory:

```bash
psql -h localhost -p 5432 -U postgres -l
```

**Fix.** Create it where you actually are, with the `OWNER` clause from Listing F.5. Note that `CREATE DATABASE` cannot run inside a transaction block, so tools that wrap statements in one will refuse it — run it from psql or with autocommit on.

### Connection exhaustion in production

**Symptom.** `FATAL: sorry, too many clients already`, appearing under load and never on your laptop.

**Cause.** A PostgreSQL server accepts a fixed number of connections — `max_connections`, 100 by default, and some of those are reserved for superusers. Each `from_conn_string` opens one connection. A FastAPI service with four workers, each opening a saver and a store per request, exhausts that quickly. The single-connection pattern in Listing F.10 is right for a script and wrong for a server.

**Diagnosis.**

```sql
SELECT count(*) FROM pg_stat_activity;
SHOW max_connections;
```

**Fix.** Open a **pool** once at startup and hand it to the adapter, rather than opening a connection per request:

**Listing F.11** — *A pool for a long-running service. Verify the keyword arguments against the version you pin — this is the shape, and these APIs move.* *(Repo: `13-Postgres-Setup/05-pooled_saver.py`)*
```python
import os
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver

DB_URI = os.environ["DB_URI"]

pool = ConnectionPool(
    conninfo=DB_URI,
    max_size=20,
    kwargs={
        "autocommit": True,
        "row_factory": dict_row,
        "prepare_threshold": 0,
    },
)

checkpointer = PostgresSaver(pool)
# graph = builder.compile(checkpointer=checkpointer)
```

`prepare_threshold=0` disables psycopg's automatic prepared statements. On a direct connection that costs a little performance; in front of **PgBouncer** in transaction-pooling mode it is mandatory, because a prepared statement made on one pooled backend will not exist on the next. Chapter 16 returns to this when the graph goes behind a real web server.

---

## F.10 Where this leaves you

You now have the thing Chapters 9 and 10 assumed: a running PostgreSQL server, a database, a role that may write to it, a connection string in an environment variable, and LangGraph's tables created. Concretely:

- PostgreSQL does **two separate jobs** for an agent — durable checkpoints via `PostgresSaver`, durable cross-thread memory via `PostgresStore` — and one database and one connection string serve both.
- The model that decodes error messages is **server → database → schema → table**, with **roles beside the databases rather than inside them**. Creating a role and letting it into a database are two steps.
- A **connection string is six answers**: scheme, user, password, host, port, database, plus options after `?`. Every connection failure is one of them being wrong.
- Verify with **`psycopg` before LangGraph**, so you always know whether the problem is the database or the graph.
- Call **`.setup()` once**, deliberately, not on every start — and use a **pool**, not a connection per request, the moment the graph is behind a server.

For the exercises that ask you to make memory durable — Exercise 10.4 in particular — the only change to your code is the swap Chapters 9 and 10 described. The database is now the boring part, which is exactly what a database should be.

**Appendix A** covers the rest of the environment: Python versions, virtual environments, API keys, and running the companion repository. **Chapter 16** takes the pooled configuration from Listing F.11 and puts it behind FastAPI, and **Chapter 17** deploys it for real.

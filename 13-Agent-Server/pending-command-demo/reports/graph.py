# A reports agent for the shop owner: a question in plain words, SQL out,
# a table or a chart back.
#
# The model writes the SQL. Plain code does everything that must not go
# wrong: it reads the schema, checks that the query only reads, runs it on a
# read-only connection, and decides between a table and a chart. A query the
# check rejects, or one that fails, goes back to the model with the error, up
# to three tries. If the tables can't answer the question at all, the model
# says so instead of writing a query. Before anything runs, the graph pauses so a person can read
# the query and say yes or no.
#
# Before you run this:
#    python -m pip install -e ".[reports]"
#    from 13-Agent-Server/pending-command-demo/
#    export OPENAI_API_KEY=...   (write_sql calls the model)
#
# It is not run on its own. reports/ask.py compiles it with a checkpointer:
#    python -m reports.ask "How much revenue did we make each month?"
#
# Expected: see reports/ask.py.

import re
import sqlite3
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel
from typing_extensions import TypedDict

from reports.shop_db import open_read_only

MAX_ATTEMPTS = 3
CHART_PATH = Path("chart.png")  # written to the folder you run from


class ReportState(TypedDict, total=False):
    question: str  # what the owner typed
    schema: str  # the CREATE TABLE statements, read by code
    dates: str  # the first and last order date, read by code
    sql: str  # the model's latest query
    error: str | None  # why the last query was rejected or failed
    attempts: int  # how many queries the model has written
    columns: list[str]  # the result's column names
    rows: list[tuple]  # the result's rows
    chart: str | None  # the chart's file path, or None for a table


class Query(BaseModel):
    """The shape the model must answer in."""

    sql: str  # one SELECT, or "" when the schema can't answer the question
    missing: str  # what the database lacks, when sql is ""


SQL_PROMPT = """You write one SQLite query that answers the shop owner's question.
Use only the tables and columns in this schema, and read its comments:
{schema}
{dates}
Write a single SELECT statement. Never change data. Add LIMIT 50.
Show product and customer names, not ids.
If these tables can't answer the question, set sql to "" and say in missing
what the database would need. Never make a value up."""

WRITES = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|vacuum)\b",
    re.IGNORECASE,
)


def read_schema(state: ReportState) -> ReportState:
    """Code, not the model: facts the database already knows."""
    with open_read_only() as conn:
        # SQLite keeps each table's CREATE statement, comments and all.
        rows = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table'")
        schema = "\n".join(row[0] for row in rows)
        # So "in November" means November 2026, not a year the model guesses.
        first, last = conn.execute("SELECT MIN(placed_on), MAX(placed_on) FROM orders").fetchone()
    dates = f"Orders run from {first} to {last}."
    return {"schema": schema, "dates": dates, "attempts": 0, "error": None}


def write_sql(state: ReportState) -> ReportState:
    """The only node that calls the model. On a retry it also sees its mistake."""
    messages = [
        SystemMessage(SQL_PROMPT.format(schema=state["schema"], dates=state["dates"])),
        HumanMessage(state["question"]),
    ]
    if state.get("error"):
        messages.append(HumanMessage(
            f"Your query:\n{state['sql']}\nwas rejected: {state['error']}\nWrite a corrected query."
        ))
    model = ChatOpenAI(model="gpt-4o-mini", temperature=0).with_structured_output(Query)
    query = model.invoke(messages)
    if not query.sql.strip():  # the honest answer: this data can't say
        return {"sql": "", "error": f"Can't answer from this database: {query.missing}"}
    return {"sql": query.sql, "attempts": state["attempts"] + 1}


def check_query(sql: str) -> str | None:
    """Return why a query is not allowed, or None if it may run."""
    text = sql.strip().rstrip(";")
    if ";" in text:
        return "Only one statement is allowed."
    if not re.match(r"(select|with)\b", text, re.IGNORECASE):
        return "Only SELECT queries are allowed."
    found = WRITES.search(text)
    if found:
        return f"{found.group(0).upper()} is not allowed in a report."
    with open_read_only() as conn:
        try:
            # EXPLAIN plans the query without running it, so a made-up
            # column or table fails here, before anyone is asked to approve.
            conn.execute(f"EXPLAIN QUERY PLAN {text}")
        except sqlite3.Error as error:
            return f"SQLite says: {error}"
    return None


def check_sql(state: ReportState) -> ReportState:
    return {"error": check_query(state["sql"])}


def approve(state: ReportState) -> ReportState:
    """Pause until a person reads the query. ask.py answers with True or False."""
    approved = interrupt({"sql": state["sql"]})
    return {"error": None if approved else "The query was not approved."}


def run_sql(state: ReportState) -> ReportState:
    """Run the approved query on a connection that cannot write."""
    with open_read_only() as conn:
        try:
            cursor = conn.execute(state["sql"])
        except sqlite3.Error as error:
            return {"error": f"SQLite says: {error}"}
        columns = [description[0] for description in cursor.description]
        return {"columns": columns, "rows": cursor.fetchall()}


def present(state: ReportState) -> ReportState:
    """Code picks the view: a label and a number per row, a few rows, is a chart."""
    rows = state["rows"]
    chartable = (
        len(state["columns"]) == 2
        and 2 <= len(rows) <= 12
        and all(isinstance(value, (int, float)) for _, value in rows)
    )
    if not chartable:
        return {"chart": None}
    import matplotlib
    matplotlib.use("Agg")  # draw to a file, no window
    import matplotlib.pyplot as plt

    labels = [str(label) for label, _ in rows]
    values = [value for _, value in rows]
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.bar(labels, values, color="#0D9488")
    ax.set_xlabel(state["columns"][0])
    ax.set_ylabel(state["columns"][1])
    ax.set_title(state["question"], fontsize=10)
    fig.tight_layout()
    fig.savefig(CHART_PATH, dpi=200)
    plt.close(fig)
    return {"chart": str(CHART_PATH)}


def after_write(state: ReportState) -> str:
    """No query means the model said the data can't answer. Stop, don't retry."""
    return "check_sql" if state["sql"] else END


def after_check(state: ReportState) -> str:
    """Rejected: try again while tries remain. Passed: ask a person."""
    if state["error"] is None:
        return "approve"
    return "write_sql" if state["attempts"] < MAX_ATTEMPTS else END


def after_approve(state: ReportState) -> str:
    return "run_sql" if state["error"] is None else END


def after_run(state: ReportState) -> str:
    if state.get("error") is None:
        return "present"
    return "write_sql" if state["attempts"] < MAX_ATTEMPTS else END


builder = StateGraph(ReportState)
builder.add_node("read_schema", read_schema)
builder.add_node("write_sql", write_sql)
builder.add_node("check_sql", check_sql)
builder.add_node("approve", approve)
builder.add_node("run_sql", run_sql)
builder.add_node("present", present)
builder.add_edge(START, "read_schema")
builder.add_edge("read_schema", "write_sql")
builder.add_conditional_edges("write_sql", after_write, ["check_sql", END])
builder.add_conditional_edges("check_sql", after_check, ["write_sql", "approve", END])
builder.add_conditional_edges("approve", after_approve, ["run_sql", END])
builder.add_conditional_edges("run_sql", after_run, ["write_sql", "present", END])
builder.add_edge("present", END)

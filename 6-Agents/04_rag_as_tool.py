# 04_rag_as_tool.py: an agent that decides when to search the docs (Chapter 7, section 7.5).
# Chapter 6's search_docs tool in a ToolNode loop with a RetryPolicy; four questions, four different paths.
# Needs OPENAI_API_KEY in .env (chat model and embeddings). Run from the repository root:
#   python "6-Agents/04_rag_as_tool.py"

import sys
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import RetryPolicy
from typing_extensions import TypedDict

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "5-Workflows" / "data"
sys.path.append(str(REPO_ROOT))
sys.path.append(str(Path(__file__).resolve().parent))
from rag_index import build_vectorstore  # noqa: E402
from util import plot_graph  # noqa: E402

from doc_tools import SIMULATE_OUTAGE, make_search_tool  # noqa: E402  (the Chapter 6 tool)

load_dotenv()


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]      # the history only; Listing 7.7 adds a counter


SYSTEM_PROMPT = (
    "You answer questions from Brightleaf employees. "
    "For anything covered by the employee handbook, call search_docs "
    "and answer ONLY from the passages it returns, citing them as [Chunk N]. "
    "If a question has several distinct parts, search for each part separately. "
    "If the passages don't answer the question, search again with different "
    "words before you answer; a policy code such as HR-03 alone finds little, "
    "so search for the policy's title or topic too. "
    "For general knowledge, answer directly without searching."
)


def build_agent(vectorstore, llm=None):
    search_docs = make_search_tool(vectorstore)
    tools = [search_docs]

    llm = llm or ChatOpenAI(model="gpt-4o-mini", temperature=0)
    llm_with_tools = llm.bind_tools(tools)  # advertise; the graph executes

    def call_llm(state: AgentState) -> dict:
        response = llm_with_tools.invoke(
            [SystemMessage(SYSTEM_PROMPT)] + state["messages"]
        )
        return {"messages": [response]}

    builder = StateGraph(AgentState)
    builder.add_node("llm", call_llm)
    # ToolNode's default error handler returns bad-argument errors to the model
    # and re-raises everything else, so the RetryPolicy below sees transient
    # failures (ConnectionError) and re-runs the node.
    builder.add_node(
        "tools",
        ToolNode(tools),
        retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.5,
                                 retry_on=ConnectionError),
    )
    builder.add_edge(START, "llm")
    # tools_condition: "tools" if the last AIMessage has tool_calls, else END.
    builder.add_conditional_edges("llm", tools_condition)
    builder.add_edge("tools", "llm")  # the back edge that makes it an agent
    return builder.compile()


def summarize_run(messages: list) -> None:
    for msg in messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            calls = ", ".join(
                f"{c['name']}({', '.join(f'{k}={v!r}' for k, v in c['args'].items())})"
                for c in msg.tool_calls
            )
            print(f"  model turn -> {len(msg.tool_calls)} tool call(s): {calls}")
        elif isinstance(msg, ToolMessage):
            cited = [s["chunk"] for s in (msg.artifact or [])]
            print(f"  tool result -> {msg.name}: {len(cited)} passage(s), status={msg.status}")
    tool_turns = sum(1 for m in messages if isinstance(m, AIMessage) and m.tool_calls)
    if tool_turns == 0:
        print("  model turn -> answered directly, no tools")
    print(f"\n  Answer: {messages[-1].content}\n")


def main() -> None:
    print(f"Building FAISS index from {DOCS_DIR} ...")
    vectorstore = build_vectorstore(DOCS_DIR)  # once, before any question
    agent = build_agent(vectorstore)
    run_config = {"recursion_limit": 10}       # a hard cap on laps (section 7.6)

    graph_image_path = Path(__file__).resolve().parent / "diagrams" / "04_rag_as_tool.png"
    graph_image_path.parent.mkdir(exist_ok=True)
    plot_graph(agent, graph_image_path)

    questions = [
        ("Q1", "How many vacation days do I get, and can I carry unused days into next year?", 0),
        ("Q2", "Compare HR-03 and HR-04.", 0),
        ("Q3", "What is the capital of Canada?", 0),
        ("Q4", "What is the home office allowance?", 1),  # 1 simulated failure
    ]
    for label, question, failures in questions:
        SIMULATE_OUTAGE["remaining_failures"] = failures
        print("=" * 70)
        print(f"{label}: {question}")
        print("=" * 70)
        initial_state = {"messages": [HumanMessage(question)]}
        result = agent.invoke(initial_state, config=run_config)
        summarize_run(result["messages"])


if __name__ == "__main__":
    main()

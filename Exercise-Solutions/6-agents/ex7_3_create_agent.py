# ex7_3_create_agent.py: 04_rag_as_tool.py's agent rebuilt with create_agent (Chapter 7, Exercise 7.3; Appendix B, Listing B.23).
# Same search_docs tool, same system prompt, same Q1-Q3; the loop is built for you.
# Needs OPENAI_API_KEY in .env (chat model and embeddings). Run from the repository root:
#   python "Exercise-Solutions/6-agents/ex7_3_create_agent.py"
# Expected output (wording varies): Q1 and Q2 call search_docs (Q2 once per policy code),
# Q3 answers with no tool call, as in 04_rag_as_tool.py.

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(REPO_ROOT / "6-Agents"))        # doc_tools.py lives beside the chapter example
load_dotenv(REPO_ROOT / ".env")

from doc_tools import search_docs  # noqa: E402  the same tool 04_rag_as_tool.py uses

SYSTEM_PROMPT = (                                  # copied from 04_rag_as_tool.py
    "You answer questions from Brightleaf employees. "
    "For anything covered by the employee handbook, call search_docs "
    "and answer ONLY from the passages it returns, citing them as [Chunk N]. "
    "If a question has several distinct parts, search for each part separately. "
    "For general knowledge, answer directly without searching."
)

agent = create_agent(model="openai:gpt-4o-mini",
                     tools=[search_docs],
                     system_prompt=SYSTEM_PROMPT)

questions = [
    "How many vacation days do I get, and can I carry unused days into next year?",
    "Compare HR-03 and HR-04.",
    "What is the capital of Canada?",
]
for number, question in enumerate(questions, 1):
    initial_state = {"messages": [HumanMessage(question)]}
    result = agent.invoke(initial_state, config={"recursion_limit": 10})
    searches = [call["args"] for message in result["messages"]
                for call in getattr(message, "tool_calls", [])]
    print(f"Q{number}: {question}")
    print(f"  search_docs calls: {searches or 'none'}")
    print(f"  answer: {result['messages'][-1].content}\n")

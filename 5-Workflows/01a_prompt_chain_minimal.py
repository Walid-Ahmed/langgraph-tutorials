# 01a_prompt_chain_minimal.py: prompt chaining in four steps (Chapter 5, Listing 5.1).
# Draft, fact-check, improve, format: each node makes one model call and writes one field,
# and the next node reads it. The longer 01_prompt_chaining.py also saves an HTML report.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "5-Workflows/01a_prompt_chain_minimal.py"

from typing_extensions import TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

load_dotenv()                                   # reads OPENAI_API_KEY from .env

llm = ChatOpenAI(model="gpt-4o", temperature=0)


class ContentState(TypedDict):
    topic: str
    draft: str                  # written by generate_draft
    fact_check_results: str     # written by fact_check
    improved_content: str       # written by improve_content
    final_draft: str            # written by format_output (HTML)


def generate_draft(state: ContentState) -> dict:
    prompt = f"Write a 60-word paragraph for beginners about: {state['topic']}"
    return {"draft": llm.invoke(prompt).content}     # .content is the reply's text


def fact_check(state: ContentState) -> dict:
    prompt = ("You are a strict technical editor. List at most two claims in this paragraph "
              "that are wrong, vague or missing a key detail, one short line each.\n\n"
              f"{state['draft']}")
    return {"fact_check_results": llm.invoke(prompt).content}


def improve_content(state: ContentState) -> dict:
    prompt = ("Rewrite the paragraph to fix these issues. Keep it under 60 words. "
              "Reply with the paragraph only.\n\n"
              f"Paragraph:\n{state['draft']}\n\nIssues:\n{state['fact_check_results']}")
    return {"improved_content": llm.invoke(prompt).content}


def format_output(state: ContentState) -> dict:
    prompt = ("Format this paragraph as HTML: a short <h2> title of at most six words, "
              "then the paragraph in a <p>. Reply with the HTML only, no code fences.\n\n"
              f"{state['improved_content']}")
    return {"final_draft": llm.invoke(prompt).content}


builder = StateGraph(ContentState)
builder.add_node("generate_draft", generate_draft)
builder.add_node("fact_check", fact_check)
builder.add_node("improve_content", improve_content)
builder.add_node("format_output", format_output)
builder.add_edge(START, "generate_draft")       # one straight line: no branches, no reducers
builder.add_edge("generate_draft", "fact_check")
builder.add_edge("fact_check", "improve_content")
builder.add_edge("improve_content", "format_output")
builder.add_edge("format_output", END)
app = builder.compile()

initial_state = {"topic": "what a checkpointer does in LangGraph, the Python library for agent graphs"}   # the other fields are not set yet
result = app.invoke(initial_state)

print("DRAFT:\n" + result["draft"] + "\n")
print("FACT CHECK:\n" + result["fact_check_results"] + "\n")
print("IMPROVED:\n" + result["improved_content"] + "\n")
print("FINAL HTML:\n" + result["final_draft"])

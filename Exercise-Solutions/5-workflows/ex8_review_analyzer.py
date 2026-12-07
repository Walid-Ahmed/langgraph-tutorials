# Run from the repository root:
#   python "Exercise-Solutions/5-workflows/ex8_review_analyzer.py"
#
# Exercise 5.7 — A review analyzer (Appendix B, Listing B.17)
#
# What it does:
#   An online shop wants a quick look at each customer review before a person
#   reads it. split_sentences breaks the review into a list of sentences; then
#   two branches run side by side on that list: find_longest picks the longest
#   sentence and count_words counts the words in each one. write_report waits
#   for both and turns them into a short report. Finally the graph is drawn.
#
# What it demonstrates:
#   - a fan-out can start from any node, not only START: both branches have an
#     edge from split_sentences, so they wait for the split and then run together
#   - both branches READ the same field (sentences) but each WRITES its own
#     (longest, word_counts), so no reducer is needed
#   - the fan-in node (write_report) runs once, after both branches finish
#
# Prerequisites: `pip install -r requirements.txt`. No API key, no model call.
# Drawing the graph uses util.plot_graph, which needs internet access to
# render the PNG (it prints a note and carries on if it can't).
#
# Expected output:
#   the report (4 sentences, 40 words, words per sentence [8, 4, 22, 6], the
#   longest sentence), then the updates step by step: split_sentences first,
#   count_words and find_longest next (same step, either order), write_report
#   last, and "Graph saved to review_analyzer_graph.png".

import re
import sys
from pathlib import Path

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

sys.path.append(str(Path(__file__).resolve().parents[2]))   # util.py is at the repo root
from util import plot_graph


class ReviewState(TypedDict):
    review: str               # the text the customer wrote
    sentences: list[str]      # written only by split_sentences
    longest: str              # written only by find_longest
    word_counts: list[int]    # written only by count_words: one number per sentence
    report: str               # written only by write_report


def split_sentences(state: ReviewState) -> dict:
    # Split after ".", "!" or "?" followed by a space. Simple, and good enough
    # for a review; a real app might use a proper sentence splitter instead.
    pieces = re.split(r"(?<=[.!?])\s+", state["review"].strip())
    return {"sentences": [piece for piece in pieces if piece]}


def find_longest(state: ReviewState) -> dict:
    # Branch 1: reads sentences, writes only longest (measured in words).
    # default="" covers an empty or blank review, which has no sentences at all.
    longest = max(state["sentences"], key=lambda sentence: len(sentence.split()), default="")
    return {"longest": longest}


def count_words(state: ReviewState) -> dict:
    # Branch 2: reads the same sentences, writes only word_counts.
    return {"word_counts": [len(sentence.split()) for sentence in state["sentences"]]}


def write_report(state: ReviewState) -> dict:
    # The fan-in: runs once, after both branches have written their fields.
    counts = state["word_counts"]
    report = (
        f"Sentences: {len(state['sentences'])}\n"
        f"Total words: {sum(counts)}\n"
        f"Words per sentence: {counts}\n"
        f"Longest sentence: {state['longest']}"
    )
    return {"report": report}


graph = StateGraph(ReviewState)
graph.add_node("split_sentences", split_sentences)
graph.add_node("find_longest", find_longest)
graph.add_node("count_words", count_words)
graph.add_node("write_report", write_report)

graph.add_edge(START, "split_sentences")
for branch in ("find_longest", "count_words"):
    graph.add_edge("split_sentences", branch)   # fan-out: both start after the split
    graph.add_edge(branch, "write_report")      # fan-in: the report waits for both
graph.add_edge("write_report", END)
app = graph.compile()


if __name__ == "__main__":
    review = (
        "The kettle boils water in under two minutes. "
        "I really like that. "
        "The lid is a little stiff at first, and the handle gets warm if you "
        "leave it on the base too long. "
        "Overall, good value for the price!"
    )
    initial_state = {"review": review}

    result = app.invoke(initial_state)
    print(result["report"])

    print("\nstep by step (stream_mode='updates'):")
    for update in app.stream(initial_state, stream_mode="updates"):
        print(" ", update)

    plot_graph(app, "review_analyzer_graph.png", print_mermaid=False)

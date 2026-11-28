# 02b_routing_feedback.py: classify customer feedback with structured output, then route (Chapter 5, section 5.4).
# One classifier, three specialist nodes, and a router that reads the category from state.
# Needs OPENAI_API_KEY in .env. Run from the repository root:
#   python "5-Workflows/02b_routing_feedback.py"

from typing import Literal

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

load_dotenv()


# 1. The structured-output schema: the "form" the classifier must fill in.
class FeedbackCategory(BaseModel):
    category: Literal["positive", "negative", "neutral"] = Field(
        description="The category of the customer feedback"
    )


# 2. The state.
class State(TypedDict):
    feedback: str
    category: str       # written by classify_feedback, read by route
    response: str       # written by exactly one specialist node


# 3. temperature=0: a classification is a decision, not creative writing.
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
structured_llm = llm.with_structured_output(FeedbackCategory)


# 4. The classifier NODE: the only LLM call in the graph.
def classify_feedback(state: State) -> dict:
    result = structured_llm.invoke([
        HumanMessage(content=f"Classify this customer feedback: {state['feedback']}")
    ])
    return {"category": result.category}


# 5. The specialist nodes: one per category, each writing only `response`.
def positive_node(state: State) -> dict:
    return {"response": "Thank you for the kind words! We're happy you had a good experience. 😊"}


def negative_node(state: State) -> dict:
    return {"response": "We're sorry to hear that. Our support team will look into this issue right away."}


def neutral_node(state: State) -> dict:
    return {"response": "Thanks for your feedback. We'll take it into consideration."}


# 6. The ROUTER: pure Python, no LLM. Reads the label, names the next node.
def route(state: State) -> Literal["positive_node", "negative_node", "neutral_node"]:
    if state["category"] == "positive":
        return "positive_node"
    elif state["category"] == "negative":
        return "negative_node"
    else:
        return "neutral_node"


# 7. The wiring: one way in, a three-way fork, three ways out.
builder = StateGraph(State)

builder.add_node("classify_feedback", classify_feedback)
builder.add_node("positive_node", positive_node)
builder.add_node("negative_node", negative_node)
builder.add_node("neutral_node", neutral_node)

builder.add_edge(START, "classify_feedback")
builder.add_conditional_edges(
    "classify_feedback",
    route,
    {
        "positive_node": "positive_node",
        "negative_node": "negative_node",
        "neutral_node": "neutral_node",
    },
)

builder.add_edge("positive_node", END)      # every branch needs its own exit
builder.add_edge("negative_node", END)
builder.add_edge("neutral_node", END)

graph = builder.compile()


samples = [
    "Great service, the order arrived a day early!",
    "The app keeps crashing when I try to pay.",
    "I changed my delivery address last week.",
]
for text in samples:
    initial_state = {"feedback": text}
    result = graph.invoke(initial_state)
    print(text)
    print(f"  -> {result['category']}: {result['response']}")

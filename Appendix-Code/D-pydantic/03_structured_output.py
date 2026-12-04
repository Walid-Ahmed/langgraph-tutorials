# 03_structured_output.py: a model fills in a Pydantic form (Appendix D, Listing D.3).
# with_structured_output turns FeedbackReport into a JSON schema, the model
# answers in that shape, and Pydantic hands back a checked FeedbackReport.
# Needs OPENAI_API_KEY in the repository-root .env. Run from the repository root:
#   python "Appendix-Code/D-pydantic/03_structured_output.py"

from typing import Literal

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

load_dotenv()  # copies OPENAI_API_KEY from .env into the environment


class FeedbackReport(BaseModel):
    """A customer-feedback message, sorted and scored."""

    category: Literal["positive", "negative", "neutral"]
    score: int = Field(ge=1, le=5, description="1 = very unhappy, 5 = delighted")
    summary: str = Field(description="One short sentence in your own words")
    follow_up: str | None = Field(
        default=None, description="What the shop should do next, only if unhappy"
    )


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
structured_llm = llm.with_structured_output(FeedbackReport)

messages = [
    "The tea arrived a day early and tastes wonderful. Thank you!",
    "Second order in a row with a crushed box. I want my money back.",
]
for message in messages:
    report = structured_llm.invoke(f"Sort this customer feedback: {message}")
    print(type(report).__name__, "->", report.model_dump())

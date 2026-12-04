# 02_validators.py: your own checks with field_validator and model_validator (Appendix D, Listing D.2).
# The feedback report again. One validator tidies a single field before Pydantic
# checks it; the other checks two fields together after every field is valid.
# No API key needed. Run from the repository root:
#   python "Appendix-Code/D-pydantic/02_validators.py"

from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class FeedbackReport(BaseModel):
    category: Literal["positive", "negative", "neutral"]
    score: int = Field(ge=1, le=5)
    follow_up: str | None = None

    @field_validator("category", mode="before")
    @classmethod
    def tidy_category(cls, value):
        # mode="before" runs on the raw input, before the Literal check,
        # so "Positive!" can become "positive" instead of failing.
        if isinstance(value, str):
            return value.strip().strip("!.").lower()
        return value

    @model_validator(mode="after")
    def unhappy_needs_follow_up(self):
        # mode="after" runs once every field has passed, so self is a full report.
        if self.category == "negative" and not self.follow_up:
            raise ValueError("a negative report needs a follow_up action")
        return self


tidied = FeedbackReport(category="  Positive! ", score=4)
print("1. Tidied:", tidied)

complete = FeedbackReport(category="negative", score=1, follow_up="Send a replacement box")
print("2. Complete:", complete)

missing_action = {"category": "negative", "score": 1}
try:
    FeedbackReport.model_validate(missing_action)
except ValidationError as error:
    print("3. Rejected:", error.errors()[0]["msg"])

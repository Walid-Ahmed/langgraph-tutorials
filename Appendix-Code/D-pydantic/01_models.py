# 01_models.py: a Pydantic model, its rules, and what happens when data breaks them (Appendix D, Listing D.1).
# The customer-feedback report from Chapter 5, grown to five fields: create it,
# read it, turn it into a dict and JSON, build it back, and watch validation fail.
# No API key needed. Run from the repository root:
#   python "Appendix-Code/D-pydantic/01_models.py"

import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class FeedbackReport(BaseModel):
    category: Literal["positive", "negative", "neutral"]  # only these three strings
    score: int = Field(ge=1, le=5, description="1 = very unhappy, 5 = delighted")
    summary: str = Field(max_length=80)
    tags: list[str] = []          # optional: an empty list when not given
    follow_up: str | None = None  # optional: None when not given


# Create one from keyword arguments, then read fields as attributes.
report = FeedbackReport(category="positive", score=5, summary="Fast delivery, great tea.")
print("1. Created:", report)
print("   report.score is", report.score, "of type", type(report.score).__name__)

# Out to plain Python: a dict, or a JSON string.
report_dict = report.model_dump()
print("2. As a dict:", report_dict)
print("   As JSON:", report.model_dump_json())

# Back in: from a dict (say, from your database) or a JSON string (say, from an API).
incoming = {"category": "negative", "score": "2", "summary": "Box arrived crushed."}
from_dict = FeedbackReport.model_validate(incoming)
print("3. From a dict:", from_dict)
print("   The string '2' became the int", from_dict.score)

incoming_json = '{"category": "neutral", "score": 3, "summary": "It was fine.", "tags": ["tea"]}'
from_json = FeedbackReport.model_validate_json(incoming_json)
print("4. From JSON:", from_json)

# Data that breaks the rules raises ValidationError, with one line per problem.
bad_data = {"category": "Positive!", "score": 9, "summary": "Loved it"}
try:
    FeedbackReport.model_validate(bad_data)
except ValidationError as error:
    print("5. Rejected with", error.error_count(), "errors:")
    for problem in error.errors():
        print("  ", problem["loc"], "->", problem["msg"])

# The JSON schema: the description with_structured_output sends to a model.
schema = FeedbackReport.model_json_schema()
print("6. Schema for 'score':", json.dumps(schema["properties"]["score"]))
print("   Required fields:", schema["required"])

# Appendix D — Pydantic Cheat-Sheet


Pydantic turns up all over this book, usually for a line or two before the chapter moves on. In Chapter 5 it made a model's answer reliable enough for a router to trust. In Chapter 6 it described a tool's arguments, in Chapter 15 it acted as the cheapest guardrail you have, and in Chapter 16 it checked every request that reached the shop's backend. Each time, the chapter used only the piece it needed. This appendix puts the pieces together in one place.

The idea behind all of it is small. You describe your data as a Python class, and Pydantic checks that real data matches the description: it converts what it can, and rejects what it can't with a message that says exactly what was wrong. You'll start with the class itself (§D.1), add checks of your own (§D.2), hand the class to a model (§D.3), see where else the book plugs it in (§D.4), and finish with the errors you're most likely to meet (§D.5). The programs in §D.1, §D.2 and §D.4 need no API key.

The running example is the customer-feedback triage from Chapter 5. There, the model only had to say whether a message was positive, negative or neutral. Here, the shop wants a little more from each message: a score, a one-line summary, and a next step when the customer is unhappy.

---

## D.1 Models, fields and validation

A Pydantic **model** is a class that inherits from `BaseModel`. Each class attribute with a type hint becomes a **field**, and the type hint is a rule that every value must follow. Listing D.1 declares a five-field feedback report, then does the six things you'll do with models most often: create one, read it, turn it into a dict and JSON, build one back from a dict and from JSON, see bad data rejected, and look at the JSON schema Pydantic generates.

**Listing D.1** — *A Pydantic model, its rules, and what happens when data breaks them. (Repo: `Appendix-Code/D-pydantic/01_models.py`.)*
```python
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
```

```bash
python "Appendix-Code/D-pydantic/01_models.py"
```

**Output**
```text
1. Created: category='positive' score=5 summary='Fast delivery, great tea.' tags=[] follow_up=None
   report.score is 5 of type int
2. As a dict: {'category': 'positive', 'score': 5, 'summary': 'Fast delivery, great tea.', 'tags': [], 'follow_up': None}
   As JSON: {"category":"positive","score":5,"summary":"Fast delivery, great tea.","tags":[],"follow_up":null}
3. From a dict: category='negative' score=2 summary='Box arrived crushed.' tags=[] follow_up=None
   The string '2' became the int 2
4. From JSON: category='neutral' score=3 summary='It was fine.' tags=['tea'] follow_up=None
5. Rejected with 2 errors:
   ('category',) -> Input should be 'positive', 'negative' or 'neutral'
   ('score',) -> Input should be less than or equal to 5
6. Schema for 'score': {"description": "1 = very unhappy, 5 = delighted", "maximum": 5, "minimum": 1, "title": "Score", "type": "integer"}
   Required fields: ['category', 'score', 'summary']
```

Here's what each step shows.

1. **Creating.** You pass fields as keyword arguments, and read them back as attributes (`report.score`), not dict keys. `tags` and `follow_up` weren't passed, so they took their defaults. A field with a default is optional; a field without one, like `category`, is required.
2. **Dumping.** `model_dump()` returns a plain dict, ready for a graph's state, a database or `json.dumps`. `model_dump_json()` returns a JSON string directly, with `None` written as `null`.
3. **Validating a dict.** `model_validate(incoming)` is how data from outside comes in. Pydantic converts values when the meaning is clear, so the string `"2"` became the int `2`. It won't stretch further than that: `"two"` would be rejected.
4. **Validating JSON.** `model_validate_json()` parses and validates in one step, which is what you want for a request body or a model's reply.
5. **Rejecting.** Bad data raises a `ValidationError` that lists *every* problem, not just the first. Each item from `error.errors()` is a dict whose `"loc"` names the field (a tuple, because a field can be nested) and whose `"msg"` says what's wrong. Both problems here, a `category` outside the three allowed values and a `score` above 5, were found in one pass.
6. **The schema.** `model_json_schema()` describes the model in JSON Schema, a standard format other programs read. The `score` rules became `"minimum": 1` and `"maximum": 5`, and your `description` came along. This dict is exactly what `with_structured_output` sends to a model in §D.3.

**Field types.** The type hint decides what a field accepts. These are the ones the book uses:

| Type hint | Accepts | Example |
|---|---|---|
| `str`, `int`, `float`, `bool` | That type, or a value that converts cleanly (`"2"` for `int`) | `score: int` |
| `list[str]` | A list whose items are all strings | `tags: list[str] = []` |
| `dict[str, int]` | A dict with string keys and int values | `items: dict[str, int]` (Chapter 16's cart) |
| `str \| None` | A string, or `None`. Still required unless you give a default | `follow_up: str \| None = None` |
| `Literal["a", "b"]` | Only those exact values. Imported from `typing` | `category: Literal["positive", "negative", "neutral"]` |
| Another model | A nested object, validated with its own rules | `cart: CartOut` (Chapter 16) |

**Field rules.** `Field(...)` adds rules and documentation to one field:

| Inside `Field(...)` | Means | Book example |
|---|---|---|
| `ge=1, le=5` | Greater than or equal to 1, less than or equal to 5 (`gt`, `lt` for strict) | Feedback score, Chapter 5 |
| `min_length=1, max_length=500` | Length limits for a string or a list | Chapter 16's chat message |
| `pattern=r"^[A-Z]{3}$"` | The string must match a regular expression | An airport code |
| `default=1` | The value when the field isn't given | Chapter 16's quantity |
| `default_factory=list` | Builds a fresh default each time | A list of tags |
| `description="..."` | Documentation for people, and for the model in §D.3 | Every structured-output model |

One Python habit doesn't carry over. In a plain class, `tags: list[str] = []` would share one list between every object. Pydantic copies the default for each new model, so it's safe here, but `Field(default_factory=list)` says the same thing more clearly to readers who know the plain-class trap.

---

## D.2 Validators: checks of your own

Types and `Field` rules cover most needs, but sometimes the rule is yours: tidy a value before checking it, or check two fields against each other. That's what **validators** are for. A validator is a method on the model with a decorator that tells Pydantic when to run it.

**Example: a forgiving category and a required next step.** A label that arrives as `"  Positive! "` means *positive*, so you'd rather tidy it than reject it. And the shop has a rule that touches two fields: an unhappy customer must get a follow-up action.

**Listing D.2** — *A field validator that tidies one value, and a model validator that checks two fields together. (Repo: `Appendix-Code/D-pydantic/02_validators.py`.)*
```python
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
```

```bash
python "Appendix-Code/D-pydantic/02_validators.py"
```

**Output**
```text
1. Tidied: category='positive' score=4 follow_up=None
2. Complete: category='negative' score=1 follow_up='Send a replacement box'
3. Rejected: Value error, a negative report needs a follow_up action
```

`@field_validator("category", mode="before")` runs on the raw input for one field, *before* Pydantic checks the `Literal`. That's why `"  Positive! "` passes: by the time the `Literal` sees it, it's `"positive"`. The method takes `cls` and the value, and must return the value to keep (the `@classmethod` line under it is required). `@model_validator(mode="after")` runs once *after* every field has passed, so `self` is a complete report and the method can compare fields. It returns `self` when all is well and raises `ValueError` when not. Pydantic wraps that `ValueError` into the same `ValidationError` as every other problem, which is why the message starts with `Value error,`.

| Decorator | Runs | Receives | Use it to |
|---|---|---|---|
| `@field_validator("f", mode="before")` | Before the type check of `f` | The raw value | Tidy or convert input |
| `@field_validator("f")` | After the type check of `f` | The checked value | Add a rule for one field |
| `@model_validator(mode="after")` | After every field passed | The whole model, `self` | Check fields against each other |

---

## D.3 Structured output: a model fills in the form

Chapter 5 showed how `with_structured_output` turns a model's free text into an object your code can trust. The same works for a richer model. Hand it `FeedbackReport` and the model's answer comes back as a checked `FeedbackReport`, with a category, a score, a summary and, for unhappy customers, a follow-up.

**Listing D.3** — *A model fills in the feedback report. (Repo: `Appendix-Code/D-pydantic/03_structured_output.py`.)*
```python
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
```

```bash
python "Appendix-Code/D-pydantic/03_structured_output.py"
```

**Output** (the summaries' wording varies from run to run; the categories, scores and follow-ups stayed the same in each of our three runs):
```text
FeedbackReport -> {'category': 'positive', 'score': 5, 'summary': 'The customer is very happy with the early delivery and taste of the tea.', 'follow_up': None}
FeedbackReport -> {'category': 'negative', 'score': 1, 'summary': 'Customer is unhappy with the condition of the packaging and requests a refund.', 'follow_up': 'Process a refund for the customer.'}
```

Behind the one call, the steps from Chapter 5 run again. LangChain turns `FeedbackReport` into the JSON schema you saw in step 6 of Listing D.1, and sends it with the message. `ChatOpenAI` uses OpenAI's structured outputs by default (`method="json_schema"`), so the model has to reply with JSON that fits. Then Pydantic validates the reply and returns a `FeedbackReport`, so `report.score` is an int from 1 to 5, guaranteed.

Everything in the class reaches the model, so write it for the model to read. The class docstring becomes the schema's description, and each `Field(description=...)` tells the model what that field is for. The description on `follow_up`, "only if unhappy", is why the happy customer got `None` and the unhappy one got a next step. Field names matter too: `summary` invites a summary in a way `text` wouldn't.

A few options are worth knowing:

| You write | What changes |
|---|---|
| `with_structured_output(MyModel)` | Returns a `MyModel` object, as above |
| `with_structured_output(MyModel, include_raw=True)` | Returns a dict with `"raw"` (the model's message), `"parsed"` (the object, or `None`) and `"parsing_error"`, so a failure doesn't raise and you can log it |
| `with_structured_output(MyModel, method="function_calling")` | Asks through tool calling instead of structured outputs, for models that don't support the default |

---

## D.4 Pydantic elsewhere in the book

Structured output is the use you'll meet most, but the same classes plug into three other places. In each, the class works the same way; only who sends the data changes.

| Where | What the model describes | What happens on bad data | Section |
|---|---|---|---|
| A tool's `args_schema` | The arguments the model may send to a tool | The bad call is returned to the model as an error, so it can try again | §6.2–6.3, §6.7 |
| A FastAPI request or response | The JSON a browser sends, or gets back | FastAPI answers `422` before your code runs | §16.8, Appendix E |
| A graph's state | The fields every node reads | `invoke` raises before the first node runs | §2.2 |

The last row is the one the book mentions only in passing, in Chapter 2's note on state types. Listing D.4 takes Chapter 2's temperature converter and gives it a Pydantic state, with one rule: nothing is colder than absolute zero.

**Listing D.4** — *A Pydantic model as a graph's state. (Repo: `Appendix-Code/D-pydantic/04_pydantic_state.py`.)*
```python
# 04_pydantic_state.py: a Pydantic model as a graph's state (Appendix D, Listing D.4).
# Chapter 2's Celsius-to-Fahrenheit graph with a BaseModel state instead of a
# TypedDict: nodes read fields as attributes, and bad input is rejected before
# the first node runs.
# No API key needed. Run from the repository root:
#   python "Appendix-Code/D-pydantic/04_pydantic_state.py"

from pydantic import BaseModel, Field, ValidationError

from langgraph.graph import END, START, StateGraph


class TempState(BaseModel):
    celsius: float = Field(ge=-273.15)  # nothing is colder than absolute zero
    fahrenheit: float | None = None     # not set yet when the run starts


def convert(state: TempState) -> dict:
    # The node gets a TempState object, so it reads state.celsius, not state["celsius"].
    # It still returns a plain dict: only the fields it changes.
    return {"fahrenheit": state.celsius * 9 / 5 + 32}


builder = StateGraph(TempState)
builder.add_node("convert", convert)
builder.add_edge(START, "convert")
builder.add_edge("convert", END)
graph = builder.compile()

initial_state = {"celsius": 25}
result = graph.invoke(initial_state)
print("1. Result:", result)
print("   The result is a", type(result).__name__)

too_cold = {"celsius": -300}
try:
    graph.invoke(too_cold)
except ValidationError as error:
    print("2. Rejected before any node ran:", error.errors()[0]["msg"])
```

```bash
python "Appendix-Code/D-pydantic/04_pydantic_state.py"
```

**Output**
```text
1. Result: {'celsius': 25, 'fahrenheit': 77.0}
   The result is a dict
2. Rejected before any node ran: Input should be greater than or equal to -273.15
```

Three things differ from a `TypedDict` state, and two of them surprise people. First, a node receives a `TempState` object, so it reads `state.celsius`; it still *returns* a plain dict of the fields it changes. Second, `invoke` returns a dict, not a `TempState`, and it holds the values as they were stored: `25` stayed an int even though the field says `float`. Third, the check happens on the way in: `-300` is rejected before `convert` runs. Pydantic doesn't re-check what nodes return, so a state model guards your graph's input, not every step. That's why the book uses the lighter `TypedDict` almost everywhere, and puts Pydantic at the edges, where data arrives from a person, a browser or a model.

---

## D.5 Common errors

Most Pydantic trouble shows up as one of these messages:

| What you see | Why | Fix |
|---|---|---|
| `Field required [type=missing]` | A required field wasn't given. `str \| None` alone is still required | Give it a default: `follow_up: str \| None = None` |
| `Input should be 'positive', 'negative' or 'neutral'` | A value outside a `Literal` | Tidy it with a `mode="before"` validator (§D.2), or fix the input |
| `Input should be a valid integer, unable to parse string as an integer` | A value that doesn't convert, such as `"two"` | Send a number, or convert it yourself before validating |
| `Value error, ...` | Your own validator raised `ValueError` | Read the rest of the message: it's yours |
| `PydanticDeprecatedSince20: The dict method is deprecated; use model_dump instead` | Code written for Pydantic 1 | Use the version 2 names: `model_dump`, `model_validate`, `model_json_schema`, `@field_validator` |
| `AttributeError: 'dict' object has no attribute ...` | You treated a graph's result as the state model; `invoke` returns a dict | Read `result["field"]`, or `TempState.model_validate(result)` |
| A structured-output field always comes back empty or odd | The model didn't understand the field | Rename it, or improve its `description` (§D.3) |

Chapter 15 makes a point worth repeating here: a schema is a guardrail. Whenever an answer will be parsed, stored or passed to another system instead of shown to a person, a Pydantic model checks it more reliably and more cheaply than any instruction in a prompt.

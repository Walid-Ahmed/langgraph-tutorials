# weather_api.py: request and response models, errors, a router and a dependency (Appendix E, Listing E.2).
# A tiny city-weather service. POST checks its JSON body with a Pydantic model,
# GET answers 404 for an unknown city, and writing needs a bearer token.
# Prerequisite: pip install -r "Appendix-Code/E-fastapi/requirements.txt"
# Run from the repository root:
#   uvicorn weather_api:app --app-dir "Appendix-Code/E-fastapi" --reload
# The curl commands in Appendix E (section E.3) call every endpoint.

from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

# A dict stands in for a database so the example needs nothing else.
READINGS = {"cairo": 31.0, "paris": 12.5}

# Demo token only. A real service checks a token issued by its login system.
DEMO_TOKENS = {"token-amira": "amira"}
bearer = HTTPBearer()


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> str:
    """Turn the Authorization header into a user name, or stop the request with 401."""
    user = DEMO_TOKENS.get(credentials.credentials)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown token")
    return user


class ReadingIn(BaseModel):
    """What a client sends to record a temperature."""

    city: str = Field(min_length=1, max_length=40)
    celsius: float = Field(ge=-90, le=60)  # the range ever measured on Earth


class ReadingOut(BaseModel):
    """What the client gets back. Only these fields, whatever the handler returns."""

    city: str
    celsius: float
    fahrenheit: float


def to_reading_out(city: str, celsius: float) -> ReadingOut:
    return ReadingOut(city=city, celsius=celsius, fahrenheit=round(celsius * 9 / 5 + 32, 1))


weather_router = APIRouter(prefix="/weather", tags=["weather"])


@weather_router.get("/{city}", response_model=ReadingOut)
def read_city(city: str):
    key = city.lower()
    if key not in READINGS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No reading for {city}")
    return to_reading_out(key, READINGS[key])


@weather_router.post("", response_model=ReadingOut, status_code=status.HTTP_201_CREATED)
def record_reading(reading: ReadingIn, user: str = Depends(current_user)):
    # reading is a checked ReadingIn: a bad body never reaches this line (FastAPI answers 422).
    # user comes from current_user above, which ran first.
    READINGS[reading.city.lower()] = reading.celsius
    return to_reading_out(reading.city.lower(), reading.celsius)


app = FastAPI(title="Weather API")
app.include_router(weather_router)  # serves /weather/{city} and /weather

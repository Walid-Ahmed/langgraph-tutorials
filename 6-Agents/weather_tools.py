# weather_tools.py: the weather assistant's two tools (Chapter 6, Listing 6.2).
# get_weather reads live weather from Open-Meteo (free, no key); get_local_time uses Python's time zones.
# Not run directly; the Chapter 6 examples import these tools. Needs internet access.

from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

import requests
from langchain_core.tools import tool
from pydantic import BaseModel, Field

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Open-Meteo reports the sky as a number (a WMO weather code); these are the common ones.
SKY = {0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
       45: "fog", 48: "fog", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
       61: "light rain", 63: "rain", 65: "heavy rain", 71: "light snow", 73: "snow",
       75: "heavy snow", 80: "rain showers", 81: "rain showers", 82: "heavy rain showers",
       95: "thunderstorm"}

# Set failures_left above 0 to make the service "fail" that many times (Listing 6.9's retry demo).
SIMULATE_OUTAGE = {"failures_left": 0}


def find_city(city: str) -> dict | None:
    """Look a city up by name; return its coordinates and time zone, or None."""
    if SIMULATE_OUTAGE["failures_left"] > 0:
        SIMULATE_OUTAGE["failures_left"] -= 1
        print("   (simulated outage: ConnectionError)")
        raise requests.ConnectionError("weather service did not respond")
    response = requests.get(GEOCODING_URL, params={"name": city, "count": 1}, timeout=10)
    response.raise_for_status()                    # a network problem raises an exception
    results = response.json().get("results")
    return results[0] if results else None


def fetch_weather(city: str, units: str = "metric") -> dict | None:
    """Return the current weather in a city as a dict, or None if the city is unknown."""
    place = find_city(city)
    if place is None:
        return None
    unit = "fahrenheit" if units == "imperial" else "celsius"
    response = requests.get(FORECAST_URL, timeout=10, params={
        "latitude": place["latitude"], "longitude": place["longitude"],
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "temperature_unit": unit,
    })
    response.raise_for_status()
    current = response.json()["current"]
    return {"city": place["name"], "country": place.get("country", ""),
            "sky": SKY.get(current["weather_code"], "unsettled"),
            "temperature": current["temperature_2m"], "unit": "°F" if units == "imperial" else "°C",
            "humidity": current["relative_humidity_2m"], "wind_kmh": current["wind_speed_10m"]}


class WeatherInput(BaseModel):
    city: str = Field(description="A city name in English, e.g. 'Toronto' or 'Paris'.")
    units: Literal["metric", "imperial"] = Field(
        default="metric",
        description="'metric' for °C, 'imperial' for °F. Use imperial only if the user asks.",
    )


@tool(args_schema=WeatherInput)
def get_weather(city: str, units: str = "metric") -> str:
    """Get the current weather in a city: sky, temperature, humidity and wind.

    Use it for questions about weather right now, such as rain, umbrellas or what to wear.
    Do NOT use it for forecasts of future days or for climate in general.
    """
    weather = fetch_weather(city, units)
    if weather is None:
        return f"No city called '{city}' was found."     # an answer the model can pass on
    return (f"{weather['city']}: {weather['sky']}, {weather['temperature']}{weather['unit']}, "
            f"humidity {weather['humidity']}%, wind {weather['wind_kmh']} km/h")


@tool
def get_local_time(city: str) -> str:
    """Get the current local time and weekday in a city, e.g. 'Tokyo'."""
    place = find_city(city)
    if place is None:
        return f"No city called '{city}' was found."
    now = datetime.now(ZoneInfo(place["timezone"]))
    return f"{place['name']}: {now.strftime('%A %H:%M')} local time"

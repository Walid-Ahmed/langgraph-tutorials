"""Settings for the whole app, read once from the environment.

Importing this module loads `.env`, so every entry point - the CLI, the API,
a test, a notebook - gets credentials the same way. This is the single place
that knows about the environment.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

#: project root, i.e. the directory holding .env
ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")

#: provider prefix of a `provider:model` string -> the env var it needs
PROVIDER_KEYS = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "groq": "GROQ_API_KEY",
    "mistralai": "MISTRAL_API_KEY",
}

DEFAULT_MODEL = "openai:gpt-4o-mini"


@dataclass(frozen=True)
class Settings:
    model_name: str = field(
        default_factory=lambda: os.getenv("TRAVEL_PLANNER_MODEL", DEFAULT_MODEL)
    )

    @property
    def provider(self) -> str:
        return self.model_name.split(":", 1)[0] if ":" in self.model_name else "openai"

    def missing_key(self) -> str | None:
        """Name of the env var this model needs but does not have, if any."""
        var = PROVIDER_KEYS.get(self.provider)
        return var if var and not os.getenv(var) else None


settings = Settings()

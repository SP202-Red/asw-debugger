# agents/fixer/config.py
"""Settings for the fixer agent."""

import os
from pathlib import Path

from dotenv import load_dotenv

MAX_REPAIR_ATTEMPTS = 3
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def get_model_id() -> str:
    """Return the shared Gemini model id from .env / the environment."""
    load_dotenv(_PROJECT_ROOT / ".env")
    try:
        return os.environ["GEMINI_MODEL"]
    except KeyError as exc:
        raise RuntimeError("GEMINI_MODEL is not set; add it to .env") from exc
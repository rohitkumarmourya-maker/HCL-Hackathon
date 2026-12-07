"""Simple Gemini API helper for CodeSense."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env so GEMINI_API_KEY and GEMINI_MODEL are available
BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_MODEL = "gemini-3.5-flash"
FALLBACK_MODEL = "gemini-3.5-flash"   # used once if the chosen model fails (e.g. 503 overloaded)
TIMEOUT_MS = 60_000                   # never let a chat request hang


def get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL)


def ask_gemini(prompt: str, system_instruction: str = "") -> str:
    """Send a prompt to Gemini and return the plain text reply."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key":
        raise RuntimeError("GEMINI_API_KEY is missing. Set it in backend/.env")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))
    config = types.GenerateContentConfig(system_instruction=system_instruction) if system_instruction else None

    models = list(dict.fromkeys([get_gemini_model(), FALLBACK_MODEL]))
    for model in models:
        try:
            response = client.models.generate_content(model=model, contents=prompt, config=config)
            return (response.text or "").strip()
        except Exception:
            if model == models[-1]:
                raise
    return ""

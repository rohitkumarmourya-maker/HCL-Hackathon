"""Simple Gemini API helper for CodeSense."""

import os
import time
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env so GEMINI_API_KEY and GEMINI_MODEL are available
BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash")
TIMEOUT_MS = 25_000                   # fail fast so fallback models respond quickly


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

    models = list(dict.fromkeys([get_gemini_model(), *FALLBACK_MODELS]))
    last_error = None

    for attempt in range(2):
        for model in models:
            try:
                response = client.models.generate_content(model=model, contents=prompt, config=config)
                return (response.text or "").strip()
            except Exception as error:
                last_error = error
        if attempt == 0:
            time.sleep(1.0)

    raise RuntimeError(f"Gemini request failed: {last_error}")

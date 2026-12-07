"""Simple Gemini API helper for CodeSense."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load backend/.env so GEMINI_API_KEY and GEMINI_MODEL are available
BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_MODEL = "gemini-3.8-flash"


def get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL)


def ask_gemini(prompt: str, system_instruction: str = "") -> str:
    """Send a prompt to Gemini and return the plain text reply."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key":
        raise RuntimeError("GEMINI_API_KEY is missing. Set it in backend/.env")

    from google import genai

    client = genai.Client(api_key=api_key)
    model = get_gemini_model()

    # Use the Interactions API (google-genai >= 2.x), with a fallback for 1.x
    if hasattr(client, "interactions"):
        kwargs = {"model": model, "input": prompt}
        if system_instruction:
            kwargs["system_instruction"] = system_instruction
        interaction = client.interactions.create(**kwargs)
        return (interaction.output_text or "").strip()

    from google.genai import types

    config = types.GenerateContentConfig(system_instruction=system_instruction) if system_instruction else None
    response = client.models.generate_content(model=model, contents=prompt, config=config)
    return (response.text or "").strip()

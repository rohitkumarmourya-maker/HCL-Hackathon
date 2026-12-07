"""All ingestion settings in one place (override with environment variables)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    # where cloned repos and their vector DBs are stored
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("CODESENSE_DATA_DIR", BACKEND_DIR / "data")))
    # "local" = MiniLM model on this machine (no API key), "hash" = offline mock for tests
    embeddings: str = field(default_factory=lambda: os.getenv("CODESENSE_EMBEDDINGS", "local"))

    # safety limits
    max_repo_mb: int = 500
    max_file_kb: int = 1024
    max_pdf_mb: int = 25
    clone_timeout_s: int = 300

    # chunk sizes
    code_max_lines: int = 60
    code_overlap_lines: int = 8
    doc_max_chars: int = 1600

    # logs / SQL / test reports
    max_log_lines: int = 50_000

    # images
    max_image_mb: int = 10
    max_image_pixels: int = 40_000_000
    # Gemini describes each image (needs GEMINI_API_KEY, one API call per image)
    image_vision: bool = field(default_factory=lambda: os.getenv("CODESENSE_IMAGE_VISION", "false").lower() == "true")
    vision_model: str = field(default_factory=lambda: os.getenv("GEMINI_VISION_MODEL", "gemini-3.5-flash"))
    # OCR needs the Tesseract program, e.g. C:\Program Files\Tesseract-OCR\tesseract.exe
    tesseract_cmd: str = field(default_factory=lambda: os.getenv("TESSERACT_CMD", ""))

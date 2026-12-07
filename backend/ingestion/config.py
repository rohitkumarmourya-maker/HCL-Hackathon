"""All ingestion settings in one place (override with environment variables)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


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

"""Shared building blocks: the 4 segments, a file, a chunk, and two small helpers."""

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Segment(str, Enum):
    """The four sections of a repo. Each one has its own collection in the vector DB."""

    CODE = "code"
    DOCS = "docs"
    IMAGES = "images"
    LOGS_SQL = "logs_sql"


@dataclass
class SourceFile:
    path: str        # path inside the repo, e.g. "app/auth.py"
    abs_path: Path   # where it is on disk
    segment: Segment
    language: str    # python, javascript, markdown, pdf, ...


@dataclass
class Chunk:
    id: str              # evidence ID the AI cites, e.g. "code-1a2b3c..."
    segment: Segment
    path: str
    text: str
    start_line: int
    end_line: int
    chunk_type: str      # function, method, class, module, section, pdf_page, ...
    language: str = ""
    page: int = 0        # PDF page number (0 = not a PDF)
    symbol: str = ""     # e.g. "AuthService.login"
    heading: str = ""    # e.g. "Setup > Windows"
    header: str = ""     # short context added in front of the text when embedding
    extra: dict = field(default_factory=dict)

    @property
    def location(self) -> str:
        page = f"#page={self.page}" if self.page else ""
        lines = f":{self.start_line}-{self.end_line}" if self.start_line else ""  # images have no lines
        return f"{self.path}{page}{lines}"

    def embed_text(self) -> str:
        return f"{self.header}\n{self.text}" if self.header else self.text

    def metadata(self, repo_id: str, commit: str) -> dict:
        """Flat metadata for ChromaDB (only str / int / float / bool allowed)."""
        meta = {
            "repo_id": repo_id, "commit": commit, "segment": self.segment.value, "path": self.path,
            "start_line": self.start_line, "end_line": self.end_line, "page": self.page,
            "chunk_type": self.chunk_type, "language": self.language, "symbol": self.symbol,
            "heading": self.heading, "location": self.location,
        }
        for key, value in self.extra.items():
            meta[key] = ", ".join(map(str, value)) if isinstance(value, list) else value
        return meta


def make_chunk_id(segment: Segment, path: str, start: int, end: int, page: int = 0, salt: str = "") -> str:
    digest = hashlib.sha1(f"{path}|{start}|{end}|{page}|{salt}".encode()).hexdigest()[:16]
    return f"{segment.value[:4]}-{digest}"


def read_lines(path: Path) -> list[str]:
    """Read a text file as a list of lines (line 1 = index 0)."""
    text = path.read_bytes().decode("utf-8", errors="replace").lstrip("﻿")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines

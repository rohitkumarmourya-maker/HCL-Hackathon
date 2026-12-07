"""Document parser: README / Markdown / TXT / PDF -> sections -> chunks for the `docs` segment."""

from .chunker import chunk_document
from .parser import Section, parse_markdown, parse_pdf, parse_text

__all__ = ["Section", "chunk_document", "parse_markdown", "parse_pdf", "parse_text"]

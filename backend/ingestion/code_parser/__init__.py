"""Code parser: source files -> functions/classes -> chunks for the `code` segment."""

from .chunker import chunk_code_file
from .parser import Symbol, parse_code

__all__ = ["Symbol", "chunk_code_file", "parse_code"]

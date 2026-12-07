"""CodeSense ingestion: GitHub URL / ZIP -> code + document chunks -> 4-segment vector DB.

    from ingestion import ingest_repository, read_status, VectorStore, Segment

    ingest_repository("demo", github_url="https://github.com/owner/repo")
    read_status("demo")
    VectorStore("demo").search("where is the token checked?", segments=[Segment.CODE])
"""

from .common import Chunk, Segment, SourceFile, make_chunk_id
from .config import Settings
from .pipeline import ingest_repository, read_status, register_handler
from .vector_store import VectorStore

__all__ = ["Chunk", "Segment", "Settings", "SourceFile", "VectorStore", "ingest_repository",
           "make_chunk_id", "read_status", "register_handler"]

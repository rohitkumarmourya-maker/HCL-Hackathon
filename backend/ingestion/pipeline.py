"""The full ingestion flow:

    load repo -> sort files into 4 segments -> parse + chunk -> redact secrets -> embed -> vector DB

Each segment has its own parser folder (code_parser, document_parser, image_parser,
log_sql_parser) with one function(file, settings) -> list[Chunk].
"""

import json
import re
import time
from pathlib import Path

from .code_parser import chunk_code_file
from .common import Chunk, Segment
from .config import Settings
from .document_parser import chunk_document
from .image_parser import chunk_image_file
from .loader import clone_github, extract_zip, scan_repo
from .log_sql_parser import chunk_log_sql_file
from .vector_store import VectorStore

# segment -> function(file, settings) -> list[Chunk]
HANDLERS = {
    Segment.CODE: chunk_code_file,
    Segment.DOCS: chunk_document,
    Segment.IMAGES: chunk_image_file,
    Segment.LOGS_SQL: chunk_log_sql_file,
}


def register_handler(segment: Segment, handler) -> None:
    """Swap in another parser for a segment (used by tests)."""
    HANDLERS[segment] = handler


# ---------------------------------------------------------------- safety

SECRETS = [
    re.compile(r"(?i)((?:password|secret|api_?key|token)\w*\s*[:=]\s*[\"'])[^\"'\n]{6,}([\"'])"),
    re.compile(r"(AKIA[0-9A-Z]{16})"),                            # AWS keys
    re.compile(r"(gh[pousr]_[A-Za-z0-9]{36,})"),                  # GitHub tokens
]
INJECTION = re.compile(r"(?i)ignore (all )?(previous|prior) instructions|reveal (the|your) system prompt")


def clean_chunk(chunk: Chunk) -> Chunk:
    """Hide secrets before anything is stored or sent to a model, and flag prompt injection."""
    chunk.text = SECRETS[0].sub(r"\1[REDACTED]\2", chunk.text)
    for pattern in SECRETS[1:]:
        chunk.text = pattern.sub("[REDACTED]", chunk.text)
    chunk.extra["injection_suspect"] = bool(INJECTION.search(chunk.text))
    return chunk


# ---------------------------------------------------------------- status (for GET /api/repository/{id}/status)


def _write_status(repo_dir: Path, **fields) -> None:
    (repo_dir / "status.json").write_text(json.dumps(fields, indent=2))


def read_status(repo_id: str, settings: Settings | None = None) -> dict:
    path = (settings or Settings()).data_dir / "repos" / repo_id / "status.json"
    return json.loads(path.read_text()) if path.exists() else {"state": "not_found"}


# ---------------------------------------------------------------- main entry point


def ingest_repository(repo_id: str, github_url: str | None = None, zip_path: str | None = None,
                      local_dir: str | None = None, settings: Settings | None = None) -> dict:
    """Ingest one repo. Give exactly one of github_url / zip_path / local_dir."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", repo_id):
        raise ValueError("repo_id may only contain letters, digits, '-' and '_'")
    settings = settings or Settings()
    repo_dir = settings.data_dir / "repos" / repo_id
    repo_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()

    try:
        # 1. load the repo
        _write_status(repo_dir, state="running", stage="loading")
        commit = ""
        if github_url:
            root = repo_dir / "source"
            commit = clone_github(github_url, root, settings)
        elif zip_path:
            root = extract_zip(Path(zip_path), repo_dir / "source", settings)
        elif local_dir:
            root = Path(local_dir)
        else:
            raise ValueError("Give github_url, zip_path or local_dir")

        # 2. sort files into the 4 segments
        _write_status(repo_dir, state="running", stage="parsing")
        files, skipped = scan_repo(root, settings)

        # 3. parse + chunk each file with its segment's handler
        chunks = {segment: [] for segment in Segment}
        pending, errors = [], []
        for file in files:
            handler = HANDLERS.get(file.segment)
            if handler is None:
                pending.append(file.path)  # image / log files waiting for their parser
                continue
            try:
                chunks[file.segment] += [clean_chunk(c) for c in handler(file, settings)]
            except Exception as error:  # one bad file must not stop the whole repo
                errors.append(f"{file.path}: {error}")

        # 4. embed + store, one collection per segment
        _write_status(repo_dir, state="running", stage="embedding")
        (repo_dir / "manifest.json").unlink(missing_ok=True)  # re-ingest: use the current embedder
        store = VectorStore(repo_id, settings)
        for segment in Segment:
            store.clear(segment)
            unique = list({c.id: c for c in chunks[segment]}.values())  # IDs must be unique
            store.add(segment, unique, repo_id, commit)

        # 5. save a summary for the API and the next stages (BM25, code graph, agent)
        report = {
            "repo_id": repo_id,
            "commit": commit,
            "embeddings": settings.embeddings,
            "source_root": str(root),
            "files": {s.value: sum(f.segment == s for f in files) for s in Segment},
            "chunks": {s.value: len(chunks[s]) for s in Segment},
            "pending_files": pending,
            "skipped": len(skipped),
            "errors": errors,
            "seconds": round(time.time() - started, 1),
        }
        (repo_dir / "manifest.json").write_text(json.dumps(report, indent=2))
        with open(repo_dir / "chunks.jsonl", "w", encoding="utf-8") as out:
            for chunk in (c for segment in Segment for c in chunks[segment]):
                out.write(json.dumps(chunk.metadata(repo_id, commit) | {"id": chunk.id, "text": chunk.text}) + "\n")
        _write_status(repo_dir, state="ready", stage="done", chunks=report["chunks"])
        return report

    except Exception as error:
        _write_status(repo_dir, state="failed", stage="failed", error=str(error))
        raise

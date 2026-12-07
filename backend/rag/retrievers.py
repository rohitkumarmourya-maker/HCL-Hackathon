"""The 4 retrieval tools used by the CodeSense RAG agent:

1. semantic_search   - vector similarity search in ChromaDB
2. bm25_search       - exact keyword / error-message matching over chunks.jsonl
3. dependency_lookup - find symbols, callers, imports, and referenced files
4. log_search        - search logs/test failures and link them to source code
"""

import json
import math
import os
import re
from collections import Counter
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
TOP_K = 6


def _get_data_dir(settings=None) -> Path:
    if settings is not None and hasattr(settings, "data_dir"):
        return Path(settings.data_dir)
    return Path(os.getenv("CODESENSE_DATA_DIR", BACKEND_DIR / "data"))


# ---------------------------------------------------------------- helpers


def _tokenize(text: str) -> list[str]:
    """Split text into lowercase words (also splits camelCase and snake_case)."""
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return re.findall(r"[a-z0-9_]+", spaced.lower())


def load_chunks(repo_id: str, settings=None) -> list[dict]:
    """Load all saved chunks (text + metadata) from chunks.jsonl."""
    path = _get_data_dir(settings) / "repos" / repo_id / "chunks.jsonl"
    if not path.exists():
        return []

    chunks = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    return chunks


def _format_hit(chunk: dict, score: float, tool_name: str) -> dict:
    """Return every retrieval result in one simple, consistent shape."""
    return {
        "id": chunk["id"],
        "score": round(float(score), 4),
        "tool": tool_name,
        "text": chunk.get("text", ""),
        "metadata": {
            "path": chunk.get("path", ""),
            "location": chunk.get("location", ""),
            "start_line": chunk.get("start_line", 0),
            "end_line": chunk.get("end_line", 0),
            "page": chunk.get("page", 0),
            "segment": chunk.get("segment", ""),
            "chunk_type": chunk.get("chunk_type", ""),
            "symbol": chunk.get("symbol", ""),
            "heading": chunk.get("heading", ""),
        },
    }


# ---------------------------------------------------------------- 1. Semantic search


def semantic_search(repo_id: str, query: str, k: int = TOP_K, settings=None) -> list[dict]:
    """Find conceptually related code, docs, diagrams, or logs using ChromaDB embeddings."""
    from ingestion.vector_store import VectorStore

    store = VectorStore(repo_id, settings)
    hits = store.search(query, k=k)
    return [
        {
            "id": h["id"],
            "score": h["score"],
            "tool": "semantic_search",
            "text": h["text"],
            "metadata": h["metadata"],
        }
        for h in hits
    ]


# ---------------------------------------------------------------- 2. BM25 search


def bm25_search(repo_id: str, query: str, k: int = TOP_K, settings=None) -> list[dict]:
    """Find exact keywords, function names, or error messages using simple BM25."""
    chunks = load_chunks(repo_id, settings)
    query_terms = _tokenize(query)
    if not chunks or not query_terms:
        return []

    # Tokenize each chunk (text + path + symbol + heading)
    docs = [
        _tokenize(f"{c.get('path', '')} {c.get('symbol', '')} {c.get('heading', '')} {c.get('text', '')}")
        for c in chunks
    ]
    total_docs = len(docs)
    avg_len = sum(len(d) for d in docs) / total_docs or 1.0

    # Document frequency for each query word
    doc_freq = {}
    for term in set(query_terms):
        doc_freq[term] = sum(1 for d in docs if term in d)

    # Standard BM25 parameters
    k1 = 1.5
    b = 0.75

    scored = []
    for chunk, tokens in zip(chunks, docs):
        counts = Counter(tokens)
        doc_len = len(tokens)
        score = 0.0

        for term in query_terms:
            tf = counts[term]
            if tf == 0:
                continue
            df = doc_freq[term]
            idf = math.log((total_docs - df + 0.5) / (df + 0.5) + 1.0)
            score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * doc_len / avg_len))

        if score > 0:
            scored.append(_format_hit(chunk, score, "bm25_search"))

    scored.sort(key=lambda h: h["score"], reverse=True)
    return scored[:k]


# ---------------------------------------------------------------- 3. Dependency lookup


def dependency_lookup(repo_id: str, query: str, k: int = TOP_K, settings=None) -> list[dict]:
    """Find affected components: matching symbols/files and chunks that call or reference them."""
    chunks = load_chunks(repo_id, settings)
    if not chunks:
        return []

    # Extract meaningful terms from the query (ignore very short words)
    terms = [t for t in _tokenize(query) if len(t) >= 3]
    if not terms:
        return []

    scored = []
    for chunk in chunks:
        path = str(chunk.get("path", "")).lower()
        symbol = str(chunk.get("symbol", "")).lower()
        calls = str(chunk.get("calls", "")).lower()
        ref_files = str(chunk.get("referenced_files", "")).lower()
        ref_symbols = str(chunk.get("referenced_symbols", "")).lower()
        text_lower = str(chunk.get("text", "")).lower()

        score = 0.0
        for term in terms:
            if term in symbol:
                score += 4.0      # direct symbol match
            if term in path:
                score += 3.0      # direct file match
            if term in calls:
                score += 3.0      # this function calls the target
            if term in ref_files or term in ref_symbols:
                score += 2.5      # log/diagram/SQL references this file or symbol
            if f"import {term}" in text_lower or f"from {term}" in text_lower:
                score += 2.5      # imports the target module

        if score > 0:
            scored.append(_format_hit(chunk, score, "dependency_lookup"))

    scored.sort(key=lambda h: h["score"], reverse=True)
    return scored[:k]


# ---------------------------------------------------------------- 4. Log search


def log_search(repo_id: str, query: str, k: int = TOP_K, settings=None) -> list[dict]:
    """Investigate failures in logs and test reports, then pull in linked code chunks."""
    chunks = load_chunks(repo_id, settings)
    if not chunks:
        return []

    query_terms = set(_tokenize(query))
    log_hits = []
    linked_files = set()
    linked_symbols = set()

    # Step 1: score chunks in the logs_sql segment
    for chunk in chunks:
        if chunk.get("segment") != "logs_sql":
            continue

        haystack = " ".join([
            str(chunk.get("path", "")),
            str(chunk.get("error_types", "")),
            str(chunk.get("max_level", "")),
            str(chunk.get("test_status", "")),
            str(chunk.get("text", "")),
        ])
        tokens = set(_tokenize(haystack))
        overlap = len(query_terms & tokens)

        score = float(overlap)
        if chunk.get("max_level") in ("ERROR", "CRITICAL"):
            score += 2.0
        if chunk.get("has_traceback"):
            score += 1.5
        if chunk.get("test_status") == "failed":
            score += 2.0

        if score > 0:
            log_hits.append((score, chunk))

    log_hits.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, chunk in log_hits[:k]:
        results.append(_format_hit(chunk, score, "log_search"))
        for f in str(chunk.get("referenced_files", "")).split(","):
            if f.strip():
                linked_files.add(f.strip())
        for s in str(chunk.get("referenced_symbols", "")).split(","):
            if s.strip():
                linked_symbols.add(s.strip())

    # Step 2: if logs mention code files/symbols, also include matching code chunks
    if len(results) < k and (linked_files or linked_symbols):
        for chunk in chunks:
            if chunk.get("segment") != "code":
                continue
            if chunk.get("path") in linked_files or chunk.get("symbol") in linked_symbols:
                results.append(_format_hit(chunk, 1.5, "log_search"))
                if len(results) >= k:
                    break

    return results[:k]

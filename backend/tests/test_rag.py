"""Simple unit tests for the 4 retrievers, tool-selection agent, and RAG pipeline."""

import json
from types import SimpleNamespace

from rag import TOP_K, answer_query, bm25_search, dependency_lookup, log_search
from rag.agent import fallback_select_tools
from rag.pipeline import build_rag_prompt


def _write_sample_chunks(tmp_path):
    """Create a small fake ingested repo with chunks.jsonl."""
    settings = SimpleNamespace(data_dir=tmp_path)
    repo_dir = tmp_path / "repos" / "demo"
    repo_dir.mkdir(parents=True)

    chunks = [
        {
            "id": "code-001",
            "segment": "code",
            "path": "app/auth.py",
            "location": "app/auth.py:10-25",
            "start_line": 10,
            "end_line": 25,
            "page": 0,
            "chunk_type": "method",
            "symbol": "AuthService.login",
            "heading": "",
            "calls": "verify_password, create_token",
            "text": "def login(self, email, password):\n    if not verify_password(password):\n        raise InvalidTokenError('Invalid password')",
        },
        {
            "id": "code-002",
            "segment": "code",
            "path": "app/routes.py",
            "location": "app/routes.py:5-18",
            "start_line": 5,
            "end_line": 18,
            "page": 0,
            "chunk_type": "function",
            "symbol": "login_route",
            "heading": "",
            "calls": "AuthService.login",
            "text": "from app.auth import AuthService\ndef login_route(req):\n    return AuthService().login(req.email, req.password)",
        },
        {
            "id": "logs-001",
            "segment": "logs_sql",
            "path": "logs/app.log",
            "location": "logs/app.log:1-4",
            "start_line": 1,
            "end_line": 4,
            "page": 0,
            "chunk_type": "log",
            "symbol": "",
            "heading": "",
            "max_level": "ERROR",
            "has_traceback": True,
            "error_types": "InvalidTokenError",
            "referenced_files": "app/auth.py",
            "referenced_symbols": "AuthService.login, InvalidTokenError",
            "text": "2026-05-01 ERROR InvalidTokenError at app/auth.py:12 in AuthService.login",
        },
    ]

    # Add extra filler chunks so we can test top_k = 6 limit
    for i in range(3, 10):
        chunks.append({
            "id": f"code-00{i}",
            "segment": "code",
            "path": f"app/extra_{i}.py",
            "location": f"app/extra_{i}.py:1-5",
            "start_line": 1,
            "end_line": 5,
            "page": 0,
            "chunk_type": "function",
            "symbol": f"helper_{i}",
            "heading": "",
            "text": f"def helper_{i}():\n    # auth login helper {i}\n    return True",
        })

    with (repo_dir / "chunks.jsonl").open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c) + "\n")

    return settings


def test_top_k_is_six():
    assert TOP_K == 6


def test_bm25_search_and_top_k(tmp_path):
    settings = _write_sample_chunks(tmp_path)
    hits = bm25_search("demo", "InvalidTokenError login", settings=settings)
    assert 1 <= len(hits) <= 6
    assert hits[0]["id"] in ("code-001", "logs-001")


def test_dependency_lookup(tmp_path):
    settings = _write_sample_chunks(tmp_path)
    hits = dependency_lookup("demo", "what components depend on AuthService.login", settings=settings)
    ids = [h["id"] for h in hits]
    assert "code-001" in ids
    assert "code-002" in ids


def test_log_search_links_to_code(tmp_path):
    settings = _write_sample_chunks(tmp_path)
    hits = log_search("demo", "InvalidTokenError failure in logs", settings=settings)
    ids = [h["id"] for h in hits]
    assert "logs-001" in ids
    assert "code-001" in ids  # linked via referenced_files / referenced_symbols


def test_fallback_tool_selection():
    assert "log_search" in fallback_select_tools("Why did the server crash in the logs?")
    assert "dependency_lookup" in fallback_select_tools("Which modules depend on AuthService?")
    assert "bm25_search" in fallback_select_tools("Find exact error message InvalidTokenError")
    assert fallback_select_tools("How does authentication work?") == ["semantic_search"]


def test_answer_query_with_mocked_gemini(tmp_path, monkeypatch):
    settings = _write_sample_chunks(tmp_path)

    # Mock the agent and LLM calls so the test runs offline without an API key
    monkeypatch.setattr("rag.pipeline.select_retrieval_tools", lambda prompt: ["bm25_search", "log_search"])
    monkeypatch.setattr(
        "rag.pipeline.ask_gemini",
        lambda rag_prompt, system_instruction="": "Login raises InvalidTokenError [code-001] (`app/auth.py:10-25`).",
    )

    result = answer_query("demo", "Why does login fail with InvalidTokenError?", settings=settings)
    assert result["selected_tools"] == ["bm25_search", "log_search"]
    assert 1 <= result["context_count"] <= 6
    assert len(result["citations"]) == result["context_count"]
    assert "InvalidTokenError" in result["answer"]
    assert any(c["location"] == "app/auth.py:10-25" for c in result["citations"])


def test_build_rag_prompt_includes_metadata():
    prompt = build_rag_prompt(
        "How does login work?",
        [{
            "id": "code-001",
            "tool": "bm25_search",
            "text": "def login(): pass",
            "metadata": {"location": "app/auth.py:10-25", "segment": "code", "symbol": "login"},
        }],
    )
    assert "code-001" in prompt
    assert "app/auth.py:10-25" in prompt
    assert "How does login work?" in prompt

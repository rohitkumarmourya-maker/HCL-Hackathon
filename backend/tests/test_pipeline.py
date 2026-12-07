import shutil
import zipfile

import pytest

from ingestion import Chunk, Segment, VectorStore, ingest_repository, make_chunk_id, read_status, register_handler
from ingestion.loader import extract_zip
from ingestion.pipeline import HANDLERS


@pytest.fixture
def report(sample_repo, settings):
    return ingest_repository("demo", local_dir=sample_repo, settings=settings)


def test_report_and_status(report, settings):
    assert report["files"] == {"code": 2, "docs": 3, "images": 1, "logs_sql": 1}
    assert report["chunks"]["code"] > 4 and report["chunks"]["docs"] >= 5
    assert report["chunks"]["logs_sql"] == 2                      # schema.sql: CREATE TABLE + schema summary
    assert report["chunks"]["images"] == 0 and report["pending_files"] == []
    assert [e.split(":")[0] for e in report["errors"]] == ["docs/diagram.png"]  # fake PNG is reported, not fatal
    assert read_status("demo", settings)["state"] == "ready"
    assert read_status("nope", settings)["state"] == "not_found"


def test_four_collections(report, settings):
    counts = VectorStore("demo", settings).count()
    assert counts == {"code": report["chunks"]["code"], "docs": report["chunks"]["docs"], "images": 0,
                      "logs_sql": report["chunks"]["logs_sql"]}


def test_search_and_evidence_ids(report, settings):
    store = VectorStore("demo", settings)
    hits = store.search("AuthService login password", [Segment.CODE], k=3)
    assert hits[0]["metadata"]["path"] == "app/auth.py"
    assert any(h["metadata"]["symbol"] == "AuthService.login" for h in hits)
    assert store.get([hits[0]["id"]])[0]["location"] == hits[0]["location"]

    pdf_hits = store.search("JWT tokens", [Segment.DOCS], k=5)
    assert any(h["metadata"]["page"] == 1 for h in pdf_hits)


def test_secrets_and_injection(report, settings):
    store = VectorStore("demo", settings)
    code_texts = store.collection(Segment.CODE).get()["documents"]
    assert not any("super-secret-value-123" in t for t in code_texts)
    notes = store.collection(Segment.DOCS).get(where={"path": "docs/notes.txt"})
    assert notes["metadatas"][0]["injection_suspect"] is True


def test_teammate_handler_plugs_in(sample_repo, settings):
    def sql_handler(file, settings):
        text = file.abs_path.read_text()
        return [Chunk(make_chunk_id(Segment.LOGS_SQL, file.path, 1, 1), Segment.LOGS_SQL, file.path, text, 1, 1, "sql")]

    original = HANDLERS[Segment.LOGS_SQL]
    register_handler(Segment.LOGS_SQL, sql_handler)
    try:
        report = ingest_repository("demo2", local_dir=sample_repo, settings=settings)
    finally:
        register_handler(Segment.LOGS_SQL, original)
    assert report["chunks"]["logs_sql"] == 1
    hit = VectorStore("demo2", settings).search("CREATE TABLE users", [Segment.LOGS_SQL])[0]
    assert hit["location"] == "db/schema.sql:1-1"


def test_zip_upload(sample_repo, settings, tmp_path):
    archive = shutil.make_archive(str(tmp_path / "upload"), "zip", sample_repo.parent, sample_repo.name)
    report = ingest_repository("zipdemo", zip_path=archive, settings=settings)
    assert report["chunks"]["code"] > 4


def test_zip_slip_is_blocked(tmp_path, settings):
    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("../../evil.py", "x = 1")
    with pytest.raises(ValueError):
        extract_zip(archive, tmp_path / "out", settings)


def test_bad_inputs(settings, sample_repo):
    with pytest.raises(ValueError):
        ingest_repository("../evil", local_dir=sample_repo, settings=settings)
    with pytest.raises(ValueError):
        ingest_repository("x", github_url="https://evil.com/a/b", settings=settings)

import json

import pytest

from conftest import write
from ingestion import Segment, Settings, SourceFile
from ingestion.loader import classify
from ingestion.log_sql_parser import chunk_log_sql_file

APP_LOG = """
2024-05-01 10:00:00,123 INFO app.server Starting server on :8000
2024-05-01 10:00:05,010 ERROR app.auth Login failed
Traceback (most recent call last):
  File "/srv/project/app/auth.py", line 42, in login
    user = self.repo.find_by_email(email)
PermissionError: bad credentials
2024-05-01 10:00:06,000 WARNING app.server Slow request /login 1200ms
"""

SCHEMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email VARCHAR(255) NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    note TEXT DEFAULT 'a;b'
);
INSERT INTO users (id, email) VALUES (1, 'a@x.com');
"""

JUNIT = """
<testsuites><testsuite name="pytest">
  <testcase classname="tests.test_auth" name="test_login_ok" time="0.01"/>
  <testcase classname="tests.test_auth" name="test_login_bad" time="0.02">
    <failure message="PermissionError: bad credentials">Traceback (most recent call last):
  File "/ci/app/auth.py", line 42, in login
PermissionError: bad credentials</failure>
  </testcase>
</testsuite></testsuites>
"""


def parse(root, rel, content):
    write(root, rel, content)
    return chunk_log_sql_file(SourceFile(rel, root / rel, Segment.LOGS_SQL, rel.rsplit(".", 1)[-1]), Settings())


def test_log_entries_levels_and_links(sample_repo):
    [chunk] = parse(sample_repo, "logs/app.log", APP_LOG)
    assert chunk.chunk_type == "log" and (chunk.start_line, chunk.end_line) == (1, 7)
    assert chunk.extra["log_levels"] == ["INFO", "WARN", "ERROR"] and chunk.extra["max_level"] == "ERROR"
    assert chunk.extra["has_traceback"] and chunk.extra["error_types"] == ["PermissionError"]
    assert chunk.extra["referenced_files"] == ["app/auth.py"]          # /srv/project/app/auth.py -> repo path
    assert chunk.extra["file_line_refs"] == ["app/auth.py:42"]
    assert "login" in chunk.extra["referenced_symbols"]
    assert chunk.metadata("demo", "")["referenced_files"] == "app/auth.py"


def test_long_log_never_splits_an_entry(sample_repo):
    lines = [f"2024-05-01 10:00:{i % 60:02d} INFO request {i}" for i in range(200)]
    chunks = parse(sample_repo, "logs/big.log", "\n".join(lines))
    assert [(c.start_line, c.end_line) for c in chunks] == [(1, 80), (81, 160), (161, 200)]


def test_json_lines_log(sample_repo):
    rows = [{"timestamp": "2024-05-01T10:00:00Z", "level": "info", "msg": "ok"},
            {"timestamp": "2024-05-01T10:00:01Z", "level": "error", "msg": "db down",
             "exc_info": 'Traceback (most recent call last):\n  File "app/auth.py", line 3, in login\nConnectionError'}]
    [chunk] = parse(sample_repo, "logs/app.jsonl", "\n".join(json.dumps(r) for r in rows))
    assert chunk.extra["max_level"] == "ERROR" and chunk.extra["referenced_files"] == ["app/auth.py"]


def test_sql_tables_and_foreign_keys(sample_repo):
    chunks = parse(sample_repo, "db/schema.sql", SCHEMA)
    assert [c.chunk_type for c in chunks] == ["sql_ddl", "sql_ddl", "sql_script", "sql_schema_summary"]
    users, orders, insert, summary = chunks
    assert (users.symbol, users.start_line, users.end_line) == ("users", 1, 4)
    assert orders.extra["columns"] == ["id", "user_id", "note"]          # the ';' inside 'a;b' is not a split
    assert orders.extra["foreign_keys"] == ["user_id -> users(id)"]
    assert orders.extra["referenced_symbols"] == ["orders", "users"]
    assert insert.extra["tables"] == ["users"]
    assert summary.extra["foreign_keys"] == ["orders.user_id -> users(id)"]


def test_junit_report(sample_repo):
    write(sample_repo, "tests/test_auth.py", "def test_login_ok(): pass\n")
    summary, failure = parse(sample_repo, "reports/junit.xml", JUNIT)
    assert summary.extra["tests_total"] == 2 and summary.extra["tests_failed"] == 1
    assert failure.chunk_type == "test_failure" and failure.symbol == "test_login_bad"
    assert failure.extra["referenced_files"] == ["tests/test_auth.py", "app/auth.py"]
    assert failure.location == "reports/junit.xml"                     # no line numbers for a test case


def test_xml_attack_is_rejected(sample_repo):
    evil = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><testsuite>&e;</testsuite>'
    with pytest.raises(Exception):
        parse(sample_repo, "reports/junit.xml", evil)


def test_loader_routes_logs_and_reports():
    assert classify("junit.xml")[0] == Segment.LOGS_SQL
    assert classify("test-results.json")[0] == Segment.LOGS_SQL
    assert classify("server-log.txt")[0] == Segment.LOGS_SQL
    assert classify("CHANGELOG.txt")[0] == Segment.DOCS
    assert classify("catalog.json")[0] == Segment.CODE

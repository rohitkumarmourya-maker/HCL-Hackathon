"""Turn a log / SQL / test-report file into chunks for the `logs_sql` segment."""

import json
from pathlib import Path

from ..common import Chunk, Segment, SourceFile, make_chunk_id, read_lines
from ..config import Settings
from ..linking import repo_root
from .logs import log_pieces
from .reports import junit_tests, pytest_json_tests, report_pieces, text_report_pieces
from .sql import sql_pieces


def chunk_log_sql_file(file: SourceFile, settings: Settings) -> list[Chunk]:
    lines = read_lines(file.abs_path)[:settings.max_log_lines]  # cut huge files; line numbers stay correct
    text = "\n".join(lines)
    root = repo_root(file)
    ext = Path(file.path).suffix.lower()

    if ext == ".sql":
        pieces = sql_pieces(text)
    elif ext == ".xml":
        tests = junit_tests(text)
        pieces = report_pieces(tests, "junit", root) if tests is not None else text_report_pieces(text, root)
    elif ext in (".html", ".htm"):
        pieces = text_report_pieces(text, root)
    elif ext == ".json" and _is_pytest_report(text):
        pieces = report_pieces(pytest_json_tests(json.loads(text)), "pytest-json", root)
    elif ext == ".csv":
        pieces = log_pieces(lines, root)
        for p in pieces:
            p.update(type="csv", header=f"CSV columns: {lines[0][:300] if lines else ''}")
    else:  # .log, .txt, .out, .jsonl, other .json
        pieces = log_pieces(lines, root)

    return [_to_chunk(file, n, p) for n, p in enumerate(pieces)]


def _is_pytest_report(text: str) -> bool:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return False
    return isinstance(data, dict) and isinstance(data.get("tests"), list) and "summary" in data


def _to_chunk(file: SourceFile, n: int, piece: dict) -> Chunk:
    start, end = piece.get("start", 0), piece.get("end", 0)
    return Chunk(
        id=make_chunk_id(Segment.LOGS_SQL, file.path, start, end, salt=f"{piece['type']}-{n}"),
        segment=Segment.LOGS_SQL,
        path=file.path,
        text=piece["text"],
        start_line=start,
        end_line=end,
        chunk_type=piece["type"],
        language=file.language,
        symbol=piece.get("symbol", ""),
        header=f"File: {file.path}\n{piece.get('header', '')}",
        extra={k: v for k, v in piece.get("extra", {}).items() if v not in (None, "", [])},
    )

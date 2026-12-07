"""Application logs (plain text or JSON lines) -> pieces of whole log entries.

A line that starts with a timestamp or a level opens a new entry; the lines after it (for
example a traceback) belong to that entry. Entries are packed into pieces of up to
MAX_LINES lines, and an entry is never cut in half.
"""

import json
import re

from ..linking import exception_types, find_references

MAX_LINES = 80
MAX_CHARS = 6000

LEVELS = "TRACE|DEBUG|INFO|NOTICE|WARN|WARNING|ERROR|ERR|CRITICAL|FATAL|SEVERE"
LEVEL = re.compile(rf"\b({LEVELS})\b")
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?Z?"       # 2024-05-01 10:00:00,123
                       r"|\d{2}/[A-Z][a-z]{2}/\d{4}:\d{2}:\d{2}:\d{2}"               # nginx / apache
                       r"|[A-Z][a-z]{2} +\d{1,2} \d{2}:\d{2}:\d{2}")                 # syslog
ENTRY_START = re.compile(rf"^\s*\[?(?:\d{{4}}-\d{{2}}-\d{{2}}|[A-Z][a-z]{{2}} +\d{{1,2}} \d{{2}}:|\d{{1,3}}(?:\.\d{{1,3}}){{3}} |(?:{LEVELS})\b)")
TRACEBACK = re.compile(r"Traceback \(most recent call last\)|^\s+at \S+[(:]", re.M)

SEVERITY = {"TRACE": 0, "DEBUG": 1, "INFO": 2, "WARN": 3, "ERROR": 4, "CRITICAL": 5}
SAME_AS = {"NOTICE": "INFO", "WARNING": "WARN", "ERR": "ERROR", "SEVERE": "ERROR", "FATAL": "CRITICAL"}


def _level(raw) -> str | None:
    level = SAME_AS.get(str(raw).upper(), str(raw).upper())
    return level if level in SEVERITY else None


def _entry(start: int, lines: list[str]) -> dict:
    first = lines[0]
    level, stamp = LEVEL.search(first), TIMESTAMP.search(first)
    return {"start": start, "end": start + len(lines) - 1, "lines": lines,
            "level": _level(level[1]) if level else None, "time": stamp[0] if stamp else ""}


def text_entries(lines: list[str]) -> list[dict]:
    entries = []
    for number, line in enumerate(lines, 1):
        if entries and not ENTRY_START.match(line):
            entries[-1]["lines"].append(line)   # continuation, e.g. a traceback line
            entries[-1]["end"] = number
        elif line.strip():
            entries.append(_entry(number, [line]))
    return entries


def json_entries(lines: list[str]) -> list[dict] | None:
    """JSON-lines logs ({"level": ..., "msg": ...} per line). None if most lines aren't JSON."""
    entries = []
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(record, dict):
            continue
        entry = _entry(number, [line])
        entry["level"] = _level(next((record[k] for k in ("level", "levelname", "severity") if k in record), ""))
        entry["time"] = str(next((record[k] for k in ("timestamp", "@timestamp", "time", "ts") if k in record), ""))
        trace = next((record[k] for k in ("exc_info", "stack_trace", "traceback") if isinstance(record.get(k), str)), "")
        if trace:
            entry["lines"].append(trace)  # show the escaped traceback as real lines
        entries.append(entry)
    filled = sum(1 for line in lines if line.strip())
    return entries if entries and len(entries) * 2 >= filled else None


def _split_big(entries: list[dict]) -> list[dict]:
    """An entry longer than MAX_LINES (e.g. a log without timestamps) is cut into windows."""
    out = []
    for e in entries:
        if len(e["lines"]) <= MAX_LINES:
            out.append(e)
            continue
        for i in range(0, len(e["lines"]), MAX_LINES):
            out.append(_entry(e["start"] + i, e["lines"][i:i + MAX_LINES]))
    return out


def log_pieces(lines: list[str], root) -> list[dict]:
    entries = json_entries(lines) or text_entries(lines)
    groups, current, size = [], [], 0
    for entry in _split_big(entries):
        text = "\n".join(entry["lines"])
        if current and (sum(len(e["lines"]) for e in current) + len(entry["lines"]) > MAX_LINES or size + len(text) > MAX_CHARS):
            groups.append(current)
            current, size = [], 0
        current.append(entry)
        size += len(text)
    if current:
        groups.append(current)

    pieces = []
    for group in groups:
        text = "\n".join("\n".join(e["lines"]) for e in group)
        levels = sorted({e["level"] for e in group if e["level"]}, key=SEVERITY.get)
        times = [e["time"] for e in group if e["time"]]
        files, file_lines, symbols = find_references(text, root)
        pieces.append({
            "text": text, "type": "log", "start": group[0]["start"], "end": group[-1]["end"],
            "header": f"Log lines {group[0]['start']}-{group[-1]['end']}, levels: {', '.join(levels) or 'none'}",
            "extra": {
                "log_levels": levels,
                "max_level": levels[-1] if levels else "",
                "error_count": sum(1 for e in group if e["level"] and SEVERITY[e["level"]] >= SEVERITY["ERROR"]),
                "first_time": times[0] if times else "",
                "last_time": times[-1] if times else "",
                "has_traceback": bool(TRACEBACK.search(text)),
                "error_types": exception_types(text),
                "referenced_files": files,
                "file_line_refs": file_lines,
                "referenced_symbols": symbols,
            },
        })
    return pieces

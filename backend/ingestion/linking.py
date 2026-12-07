"""Find the repo files and code names that a log, test report or diagram mentions.

These links go into chunk metadata (`referenced_files`, `referenced_symbols`) so the agent can
jump from a log line or a diagram label to the code chunks with the same `path` / `symbol`.
"""

import re
from pathlib import Path

CODE_EXT = r"(?:py|js|jsx|ts|tsx|mjs|cjs|java|kt|go|php|rb|cs|cpp|cc|c|h|hpp|rs|scala|sql|ya?ml|json|toml|html|vue)"

PY_FRAME = re.compile(r'File "([^"]+)", line (\d+)(?:, in ([\w<>]+))?')                 # Python traceback
JAVA_FRAME = re.compile(r"\bat ([\w$]+(?:\.[\w$]+)+)\.([\w$<>]+)\(([\w$]+\.(?:java|kt)):(\d+)\)")
JS_FRAME = re.compile(r"\bat (?:([\w$.<>]+) \()?[^\s()]*?([\w./\\@-]+\." + CODE_EXT + r"):(\d+)(?::\d+)?\)?")
ANY_PATH = re.compile(r"(?<![\w/\\.-])((?:[A-Za-z]:)?(?:[\w.@-]+[/\\])*[\w@-][\w.@-]*\." + CODE_EXT + r")(?::(\d+))?\b")
EXCEPTION = re.compile(r"\b([A-Z]\w*(?:Error|Exception|Fault))\b")
IDENTIFIER = re.compile(r"\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\b")


def repo_root(file) -> Path:
    """The repo folder, worked out from a SourceFile's absolute and relative path."""
    return file.abs_path.parents[len(Path(file.path).parts) - 1]


def resolve_path(raw: str, root: Path) -> str | None:
    """Map a path seen in a log (often absolute, e.g. /srv/app/src/x.py) to a file in the repo."""
    parts = [p for p in raw.replace("\\", "/").split("/") if p not in ("", ".", "..") and not p.endswith(":")]
    for i in range(len(parts)):  # longest suffix first: srv/app/src/x.py, app/src/x.py, src/x.py, x.py
        candidate = "/".join(parts[i:])
        if (root / candidate).is_file():
            return candidate
    return None


def _unique(items, limit=30) -> list[str]:
    return list(dict.fromkeys(i for i in items if i))[:limit]


def find_references(text: str, root: Path) -> tuple[list[str], list[str], list[str]]:
    """Return (files, "file:line" refs, symbols) mentioned in the text."""
    files, file_lines, symbols = [], [], []

    def add(raw: str, line: str | None):
        path = resolve_path(raw, root)
        if path:
            files.append(path)
            if line:
                file_lines.append(f"{path}:{line}")

    for m in PY_FRAME.finditer(text):
        add(m[1], m[2])
        if m[3] and not m[3].startswith("<"):
            symbols.append(m[3])
    for m in JAVA_FRAME.finditer(text):
        add(m[3], m[4])
        symbols += [m[1].rsplit(".", 1)[-1], m[2]]
    for m in JS_FRAME.finditer(text):
        add(m[2], m[3])
        if m[1]:
            symbols.append(m[1].rsplit(".", 1)[-1])
    for m in ANY_PATH.finditer(text):
        add(m[1], m[2])
    symbols += EXCEPTION.findall(text)
    return _unique(files), _unique(file_lines), _unique(symbols)


def exception_types(text: str) -> list[str]:
    return _unique(EXCEPTION.findall(text), 10)


def code_identifiers(text: str, limit: int = 50) -> list[str]:
    """Names that look like code (snake_case, CamelCase, dotted.names, or `backticked`).

    Used on diagram / OCR text so a label like `AuthService` links to the code symbol.
    """
    found = re.findall(r"`([A-Za-z_][\w.]*)`", text)
    for token in IDENTIFIER.findall(text):
        if len(token) >= 3 and ("_" in token or "." in token or re.search(r"[a-z][A-Z]", token)):
            found.append(token)
    return _unique(found, limit)

"""Step 1: get the repo (GitHub clone or ZIP upload) and sort its files into the 4 segments."""

import os
import re
import shutil
import stat
import subprocess
import zipfile
from pathlib import Path

from .common import Segment, SourceFile
from .config import Settings

# ---------------------------------------------------------------- which files go where

SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "env", "__pycache__", "dist", "build",
             ".next", "target", "vendor", "coverage", ".idea", ".vscode", ".pytest_cache"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", ".env"}

CODE = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".ts": "typescript",
        ".tsx": "tsx", ".java": "java", ".go": "go", ".rb": "ruby", ".rs": "rust", ".c": "c",
        ".h": "c", ".cpp": "cpp", ".hpp": "cpp", ".cs": "csharp", ".php": "php", ".kt": "kotlin",
        ".swift": "swift", ".sh": "bash", ".json": "json", ".yaml": "yaml", ".yml": "yaml",
        ".toml": "toml", ".xml": "xml", ".html": "html", ".css": "css"}
DOCS = {".md": "markdown", ".txt": "text", ".rst": "text", ".pdf": "pdf"}
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".webp", ".drawio", ".puml", ".mmd"}
LOGS_SQL = {".log", ".sql", ".csv", ".out", ".jsonl", ".ndjson"}
# app.log.txt, error-logs.json, junit.xml, test-results.xml, TEST-com.foo.xml, test_report.html
LOG_OR_REPORT_NAME = re.compile(r"(^|[._-])(logs?|junit|test[-_]?results?|test[-_]?reports?)([._-]|$)|^test-.+\.xml$", re.I)


def classify(name: str) -> tuple[Segment, str] | None:
    """Return (segment, language) for a file name, or None to skip it."""
    ext = Path(name).suffix.lower()
    if name.lower() in SKIP_FILES or name.endswith(".min.js"):
        return None
    if ext in {".txt", ".json", ".xml", ".html"} and LOG_OR_REPORT_NAME.search(name):
        return Segment.LOGS_SQL, ext[1:]
    if ext in DOCS or name.upper() in {"README", "LICENSE", "CHANGELOG"}:
        return Segment.DOCS, DOCS.get(ext, "text")
    if ext in CODE:
        return Segment.CODE, CODE[ext]
    if ext in IMAGES:
        return Segment.IMAGES, ext[1:]
    if ext in LOGS_SQL:
        return Segment.LOGS_SQL, ext[1:]
    return None


def scan_repo(root: Path, settings: Settings) -> tuple[list[SourceFile], list[str]]:
    """Walk the repo; return the useful files and the paths that were skipped."""
    files, skipped = [], []
    for folder, subdirs, names in os.walk(root):
        subdirs[:] = sorted(d for d in subdirs if d not in SKIP_DIRS)
        for name in sorted(names):
            full = Path(folder) / name
            rel = full.relative_to(root).as_posix()
            routed = classify(name)
            if routed is None or full.is_symlink():
                skipped.append(rel)
                continue
            segment, language = routed
            limit_kb = settings.max_pdf_mb * 1024 if language == "pdf" else settings.max_file_kb
            if segment in (Segment.CODE, Segment.DOCS) and not 0 < full.stat().st_size <= limit_kb * 1024:
                skipped.append(rel)
                continue
            files.append(SourceFile(rel, full, segment, language))
    return files, skipped


# ---------------------------------------------------------------- loading

GITHUB_URL = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


def _delete(path: Path) -> None:
    if path.exists():  # git makes files read-only on Windows, so make them writable first
        shutil.rmtree(path, onexc=lambda func, p, _: (os.chmod(p, stat.S_IWRITE), func(p)))


def clone_github(url: str, dest: Path, settings: Settings) -> str:
    """Shallow-clone a public GitHub repo. Returns the commit hash."""
    match = GITHUB_URL.match(url.strip())
    if not match:
        raise ValueError("Only https://github.com/<owner>/<repo> URLs are allowed")
    _delete(dest)
    clean_url = f"https://github.com/{match[1]}/{match[2]}.git"
    subprocess.run(
        ["git", "-c", "core.symlinks=false", "clone", "--depth", "1", "--", clean_url, str(dest)],
        check=True, capture_output=True, timeout=settings.clone_timeout_s,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    commit = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True)
    return commit.stdout.strip()


def extract_zip(zip_path: Path, dest: Path, settings: Settings) -> Path:
    """Safely unzip an upload. Returns the folder that holds the repo."""
    _delete(dest)
    dest.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        if sum(i.file_size for i in zf.infolist()) > settings.max_repo_mb * 1024 * 1024:
            raise ValueError("ZIP is too large")
        for info in zf.infolist():
            target = (dest / info.filename).resolve()
            if not target.is_relative_to(dest.resolve()):  # zip-slip protection
                raise ValueError(f"Unsafe path in ZIP: {info.filename}")
        zf.extractall(dest)
    # GitHub's "Download ZIP" puts everything inside one folder
    entries = list(dest.iterdir())
    return entries[0] if len(entries) == 1 and entries[0].is_dir() else dest

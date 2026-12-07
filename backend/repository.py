
import re
import stat
import shutil
import subprocess
import zipfile

from pathlib import Path, PurePosixPath
from urllib.parse import urlparse


# Directory where imported repositories are stored
REPOSITORIES_DIR = (
    Path(__file__).resolve().parent / "repositories"
)

REPOSITORIES_DIR.mkdir(parents=True, exist_ok=True)


# Ignore unnecessary directories
IGNORED_DIRS = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    ".next",
    "dist",
    "build",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    "__MACOSX",
    "coverage"
}


# Ignore sensitive or unnecessary files
IGNORED_FILES = {
    ".env",
    ".DS_Store",
    "Thumbs.db",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519"
}


IGNORED_EXTENSIONS = {
    ".pyc",
    ".exe",
    ".dll",
    ".so",
    ".pyd",
    ".pem",
    ".key",
    ".pfx",
    ".p12"
}


# Basic safety limits for hackathon
MAX_ZIP_SIZE = 50 * 1024 * 1024

MAX_EXTRACTED_SIZE = 200 * 1024 * 1024

MAX_FILES = 15000

MAX_SINGLE_FILE_SIZE = 25 * 1024 * 1024


# Check whether a file should be ignored
def should_ignore(path):

    path = Path(path)

    if any(
        part.lower() in {
            name.lower() for name in IGNORED_DIRS
        }
        for part in path.parts
    ):
        return True

    filename = path.name.lower()

    if filename in {
        name.lower() for name in IGNORED_FILES
    }:
        return True

    if filename.startswith(".env"):
        return True

    if path.suffix.lower() in IGNORED_EXTENSIONS:
        return True

    return False


# Validate and normalize a GitHub repository URL
def validate_github_url(url: str):

    parsed = urlparse(url.strip())

    if (
        parsed.scheme != "https"
        or parsed.netloc.lower() != "github.com"
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "Enter a valid HTTPS GitHub repository URL"
        )

    parts = parsed.path.strip("/").split("/")

    if len(parts) != 2:
        raise ValueError(
            "URL must contain owner and repository name"
        )

    owner, repo = parts

    repo = repo.removesuffix(".git")

    pattern = r"[A-Za-z0-9_.-]+"

    if (
        not re.fullmatch(pattern, owner)
        or not re.fullmatch(pattern, repo)
        or owner in {".", ".."}
        or repo in {".", ".."}
    ):
        raise ValueError("Invalid GitHub repository URL")

    clean_url = f"https://github.com/{owner}/{repo}.git"

    return clean_url, repo


# Clone a public GitHub repository
def clone_repository(url: str, destination: Path):

    clean_url, repo_name = validate_github_url(url)

    try:

        subprocess.run(
            [
                "git",
                "-c",
                "credential.helper=",
                "-c",
                "core.hooksPath=",
                "-c",
                "core.symlinks=true",
                "clone",
                "--depth",
                "1",
                "--",
                clean_url,
                str(destination)
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
            env={
                **__import__("os").environ,
                "GIT_TERMINAL_PROMPT": "0",
                "GCM_INTERACTIVE": "Never"
            }
        )

    except subprocess.TimeoutExpired:
        raise ValueError("Repository cloning timed out")

    except FileNotFoundError:
        raise ValueError("Git is not installed")

    except subprocess.CalledProcessError:
        raise ValueError(
            "Unable to clone repository. "
            "Check the URL and ensure it is public."
        )

    return repo_name


# Safely extract an uploaded ZIP file
def extract_zip(zip_path: Path, destination: Path):

    destination.mkdir(parents=True, exist_ok=True)

    root = destination.resolve()

    total_size = 0
    total_files = 0

    try:

        with zipfile.ZipFile(zip_path, "r") as archive:

            members = archive.infolist()

            if len(members) > MAX_FILES * 2:
                raise ValueError("ZIP contains too many entries")

            for member in members:

                filename = member.filename.replace("\\", "/")

                relative_path = PurePosixPath(filename)

                # Block unsafe paths
                if (
                    relative_path.is_absolute()
                    or ".." in relative_path.parts
                    or ":" in filename
                ):
                    raise ValueError(
                        "ZIP contains an unsafe file path"
                    )

                # Block symbolic links
                mode = member.external_attr >> 16

                if stat.S_ISLNK(mode):
                    continue

                if should_ignore(filename):
                    continue

                target = destination.joinpath(
                    *relative_path.parts
                ).resolve()

                # Ensure files stay inside the project folder
                if not target.is_relative_to(root):
                    raise ValueError("Unsafe ZIP extraction path")

                if member.is_dir():

                    target.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    continue

                total_files += 1

                total_size += member.file_size

                if total_files > MAX_FILES:
                    raise ValueError("ZIP contains too many files")

                if total_size > MAX_EXTRACTED_SIZE:
                    raise ValueError("Extracted ZIP is too large")

                if member.file_size > MAX_SINGLE_FILE_SIZE:
                    raise ValueError("ZIP contains an oversized file")

                target.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                # Extract only the validated file
                with archive.open(member) as source:
                    with target.open("wb") as output:
                        shutil.copyfileobj(source, output)

    except zipfile.BadZipFile:
        raise ValueError("Invalid or corrupted ZIP file")
def remove_readonly(func, path, exc):
    import os

    os.chmod(path, stat.S_IWRITE)
    func(path)

# Remove unnecessary files and directories
def clean_repository(root: Path):

    def clean_directory(directory):

        for item in directory.iterdir():

            relative_path = item.relative_to(root)

            # Remove symbolic links without following them
            if item.is_symlink():

                item.unlink()

                continue

            if should_ignore(relative_path):

                if item.is_dir():
                    shutil.rmtree(item, onexc=remove_readonly)

                else:
                    item.unlink()

                continue

            if item.is_dir():
                clean_directory(item)

            elif item.is_file():

                if item.stat().st_size > MAX_SINGLE_FILE_SIZE:
                    item.unlink()

    clean_directory(root)


# Count remaining repository files
def count_repository_files(root: Path):

    total_files = 0
    total_size = 0

    for item in root.rglob("*"):

        if item.is_file() and not item.is_symlink():

            total_files += 1

            total_size += item.stat().st_size

            if total_files > MAX_FILES:
                raise ValueError("Repository contains too many files")

            if total_size > MAX_EXTRACTED_SIZE:
                raise ValueError("Repository is too large")

    if total_files == 0:
        raise ValueError("No supported files found in repository")

    return total_files

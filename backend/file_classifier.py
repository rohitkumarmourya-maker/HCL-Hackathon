
from pathlib import Path

from repository import should_ignore


# Supported code extensions
CODE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".cpp", ".c", ".h", ".hpp",
    ".cs", ".go", ".rs", ".php", ".rb",
    ".html", ".css", ".scss", ".vue",
    ".swift", ".kt", ".sh", ".ipynb"
}


# Supported document extensions
DOCUMENT_EXTENSIONS = {
    ".pdf", ".md", ".txt", ".rst",
    ".docx", ".doc", ".json", ".yaml",
    ".yml", ".toml", ".ini", ".csv"
}


# Supported image and diagram extensions
IMAGE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif",
    ".svg", ".webp", ".bmp", ".drawio",
    ".ico", ".puml", ".mmd"
}


# Supported logs and database extensions
LOG_EXTENSIONS = {
    ".log", ".sql", ".sqlite",
    ".sqlite3", ".db", ".out"
}


# Common report filenames
REPORT_KEYWORDS = {
    "test-report",
    "test_report",
    "test-results",
    "test_results",
    "junit",
    "coverage",
    "pytest-report"
}


# Identify the category of a file
def classify_file(file_path: Path):

    extension = file_path.suffix.lower()

    filename = file_path.name.lower()

    # Identify reports before checking extensions
    if any(
        keyword in filename
        for keyword in REPORT_KEYWORDS
    ):
        return "logs_sql_reports"

    if extension in LOG_EXTENSIONS:
        return "logs_sql_reports"

    if extension in CODE_EXTENSIONS:
        return "code"

    if extension in IMAGE_EXTENSIONS:
        return "images"

    if extension in DOCUMENT_EXTENSIONS:
        return "documents"

    # Keep remaining files in documents/other
    return "documents"


# Scan and classify all repository files
def classify_repository(repository_path: Path):

    root = Path(repository_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository folder not found")

    categories = {
        "code": [],
        "documents": [],
        "images": [],
        "logs_sql_reports": []
    }

    # Visit every file in the repository
    for file_path in root.rglob("*"):

        if file_path.is_symlink():
            continue

        if not file_path.is_file():
            continue

        if not file_path.resolve().is_relative_to(root):
            continue

        relative_path = file_path.relative_to(root)

        if should_ignore(relative_path):
            continue

        category = classify_file(file_path)

        # Store file metadata
        file_info = {
            "name": file_path.name,
            "path": relative_path.as_posix(),
            "extension": file_path.suffix.lower(),
            "size": file_path.stat().st_size,
            "category": category
        }

        categories[category].append(file_info)

    # Sort files by their relative paths
    for category in categories:

        categories[category].sort(
            key=lambda file: file["path"]
        )

    # Calculate category counts
    counts = {
        category: len(files)
        for category, files in categories.items()
    }

    return {
        "total_files": sum(counts.values()),
        "counts": counts,
        "categories": categories
    }

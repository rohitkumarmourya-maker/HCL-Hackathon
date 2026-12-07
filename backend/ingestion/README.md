# CodeSense: ingestion

The ingestion turns a GitHub URL or a ZIP upload into a vector DB with **4 segments**:

| Segment | Collection | Handled by |
|---|---|---|
| `code` | `codesense_code` | `code_parser/` (done) |
| `docs` | `codesense_docs` | `document_parser/` (done) |
| `images` | `codesense_images` | `image_parser/` (done) |
| `logs_sql` | `codesense_logs_sql` | `log_sql_parser/` (done) |

## Folder layout

```
ingestion/
├── code_parser/
│   ├── parser.py       finds functions, classes, methods, imports, calls (Python ast + Tree-sitter)
│   └── chunker.py      one chunk per function / method / class body / leftover module code
├── document_parser/
│   ├── parser.py       splits README/Markdown by heading, TXT/RST by heading, PDF by page
│   └── chunker.py      packs paragraphs into ~1600-character chunks
├── image_parser/
│   ├── chunker.py      SVG / draw.io labels, PlantUML / Mermaid source, OCR, optional Gemini description
│   └── vision.py       Gemini image description (only if CODESENSE_IMAGE_VISION=true)
├── log_sql_parser/
│   ├── logs.py         log entries (text or JSON lines), levels, timestamps, tracebacks
│   ├── sql.py          SQLGlot: one chunk per CREATE TABLE, columns, keys, plus a schema summary
│   ├── reports.py      JUnit XML, pytest JSON and HTML test reports, one chunk per failed test
│   └── chunker.py      picks the right parser by file type
├── linking.py          finds the repo files and code names a log / report / diagram mentions
├── common.py           Segment, SourceFile, Chunk (shared by both parsers)
├── config.py           settings (data folder, limits, chunk sizes)
├── loader.py           GitHub clone / safe ZIP extract, sorts files into the 4 segments
├── vector_store.py     ChromaDB with the 4 collections + embeddings
├── pipeline.py         ingest_repository(): ties everything together
└── cli.py              try it from the terminal
```

## Flow

```
GitHub URL / ZIP ──► loader ──► code files ──► code_parser ─────┐
                              ├─► doc files ──► document_parser ─┤
                              ├─► images ────► image_parser ─────├─► hide secrets ─► embed ─► vector DB (4 collections)
                              └─► logs/sql ──► log_sql_parser ───┘
```

Every chunk stores its `path`, `start_line`, `end_line`, `page` (for PDFs), `commit`, `symbol` / `heading` and an **evidence ID** (e.g. `code-1a2b3c4d5e6f7a8b`). The AI cites the ID, and `VectorStore.get([id])` turns it back into `path:line`.

## Use it

```python
from ingestion import ingest_repository, read_status, VectorStore, Segment

ingest_repository("demo", github_url="https://github.com/pallets/itsdangerous")   # or zip_path="upload.zip"
read_status("demo")                                                               # {"state": "ready", ...}
VectorStore("demo").search("how is the signature checked?", [Segment.CODE], k=5)
```

From the terminal:

```bash
cd backend
.venv/Scripts/activate                       # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m ingestion ingest demo --github https://github.com/pallets/itsdangerous
python -m ingestion search demo "how is the signature checked?" --segment code
pytest -q
```

## Links between the segments

Log, test-report, SQL and image chunks store what they mention, so the agent can jump to the code:

| Metadata | Example | Set by |
|---|---|---|
| `referenced_files` | `src/app/auth.py` (from `/srv/app/src/app/auth.py` in a traceback) | logs, test reports, diagrams |
| `file_line_refs` | `src/app/auth.py:42` | logs, test reports |
| `referenced_symbols` | `login_user, UserNotFoundError` / `users, orders` / `AuthService` | all four kinds |
| `max_level`, `error_types`, `has_traceback` | `ERROR`, `UserNotFoundError` | logs |
| `columns`, `foreign_keys` | `orders.user_id -> users(id)` | SQL |
| `test_status` | `failed` | test reports |

Files named like `*.log.txt`, `junit.xml`, `test-results.json` or `test_report.html` go to `logs_sql`.

## Output per repo (`backend/data/repos/<repo_id>/`)

| File | Contents |
|---|---|
| `chroma/` | the vector DB |
| `status.json` | the ingestion status, for `GET /api/repository/{id}/status` |
| `manifest.json` | file and chunk counts per segment, files still waiting for a parser, errors |
| `chunks.jsonl` | every chunk, for the BM25 index and the code graph |
| `source/` | the cloned repo |

## Settings

| Env var | Default | Meaning |
|---|---|---|
| `CODESENSE_DATA_DIR` | `backend/data` | where repos and vector DBs are stored |
| `CODESENSE_EMBEDDINGS` | `local` | `local` (MiniLM, free, ~80 MB download the first time) or `hash` (offline, for tests) |
| `CODESENSE_IMAGE_VISION` | `false` | `true` = Gemini describes every image (needs `GEMINI_API_KEY`) |
| `GEMINI_VISION_MODEL` | `gemini-3.5-flash` | Gemini model for image descriptions |
| `TESSERACT_CMD` | empty | path to `tesseract.exe` to turn on OCR |

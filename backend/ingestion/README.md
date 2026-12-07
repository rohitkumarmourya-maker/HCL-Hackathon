# CodeSense: ingestion

The ingestion turns a GitHub URL or a ZIP upload into a vector DB with **4 segments**:

| Segment | Collection | Handled by |
|---|---|---|
| `code` | `codesense_code` | `code_parser/` (done) |
| `docs` | `codesense_docs` | `document_parser/` (done) |
| `images` | `codesense_images` | image parser (to be added) |
| `logs_sql` | `codesense_logs_sql` | log/SQL parser (to be added) |

## Folder layout

```
ingestion/
├── code_parser/
│   ├── parser.py       finds functions, classes, methods, imports, calls (Python ast + Tree-sitter)
│   └── chunker.py      one chunk per function / method / class body / leftover module code
├── document_parser/
│   ├── parser.py       splits README/Markdown by heading, TXT/RST by heading, PDF by page
│   └── chunker.py      packs paragraphs into ~1600-character chunks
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
                              ├─► images ────► (teammate)        ├─► hide secrets ─► embed ─► vector DB (4 collections)
                              └─► logs/sql ──► (teammate)        ┘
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

## Adding the image or log/SQL parser

Write a function that returns chunks and register it. Nothing else changes:

```python
from ingestion import Chunk, Segment, make_chunk_id, register_handler

def image_handler(file, settings):
    text = run_ocr(file.abs_path)   # your code
    return [Chunk(make_chunk_id(Segment.IMAGES, file.path, 1, 1), Segment.IMAGES, file.path, text, 1, 1, "diagram")]

register_handler(Segment.IMAGES, image_handler)
```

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

# CodeSense – Multimodal Agentic RAG AI Software Engineering Assistant

**CodeSense** is an AI-powered software engineering assistant that ingests open-source software repositories (source code, documentation, PDFs, diagrams/images, SQL schemas, application logs, and test reports) and answers engineering questions using **Agentic RAG** with **verifiable file-and-line citations** powered by **Gemini**.

---

## Table of Contents

1. [What We Built](#what-we-built)
2. [System Architecture](#system-architecture)
3. [Project Structure](#project-structure)
4. [Technology Stack](#technology-stack)
5. [Target Benchmark Repository](#target-benchmark-repository)
6. [How to Run the Project](#how-to-run-the-project)
7. [API Endpoints & Examples](#api-endpoints--examples)
8. [Evaluation & Recorded Results](#evaluation--recorded-results)
9. [Design Decisions, Security & Limitations](#design-decisions-security--limitations)

---

## What We Built

- **Authentication & Project Management (`FastAPI` + `SQLite` + `JWT`)**:
  - User registration, login, salted password hashing (`pwdlib[argon2]`), and JWT-protected API endpoints.
- **Repository Ingestion & Multimodal Indexing (`backend/ingestion/`)**:
  - Supports **Public GitHub URL** cloning and **ZIP upload** (with path-traversal / zip-slip protection and size limits).
  - Classifies files into **4 segments** (`code`, `docs`, `images`, `logs_sql`):
    - **Code Parser**: AST (Python) + Tree-sitter (JS/TS/Java/Go/etc.) chunking along functions, methods, classes, and modules with exact line numbers and call metadata.
    - **Document Parser**: Markdown/TXT/RST heading chunking + PyMuPDF page-level PDF parsing.
    - **Image Parser**: SVG / draw.io / PlantUML / Mermaid extraction, optional Tesseract OCR, and optional Gemini Vision (`CODESENSE_IMAGE_VISION=true`).
    - **Logs / SQL / Reports Parser**: Plain-text/JSON log parsing with tracebacks, SQLGlot `CREATE TABLE` + schema summary parsing, and JUnit XML/pytest/HTML test report parsing.
  - Cross-segment linking (`referenced_files`, `referenced_symbols`, `file_line_refs`) and secret redaction + prompt-injection flagging before indexing into **ChromaDB** (MiniLM embeddings) and **`chunks.jsonl`**.
- **Agentic RAG Query Processing (`backend/rag/`)**:
  - **Tool-Selection Agent (`agent.py`)**: Analyzes the user's prompt and selects the best 1–2 retrieval strategies from 4 specialized tools (with a keyword fallback):
    1. `semantic_search` — vector similarity search across ChromaDB collections.
    2. `bm25_search` — exact keyword, identifier, and error-message matching over `chunks.jsonl`.
    3. `dependency_lookup` — traces symbols, callers, imports, and cross-segment file/symbol references.
    4. `log_search` — prioritizes `ERROR`/`CRITICAL` log entries, tracebacks, and failed tests, then links directly to referenced source code.
  - **Top-6 Context Combination & Grounded Generation (`pipeline.py` + `gemini_client.py`)**:
    - Combines and deduplicates results up to **`top_k = 6`**, attaches full chunk metadata (`id`, `location`, `path`, `start_line`, `end_line`, `page`, `segment`, `symbol`), and calls Gemini (`gemini-3.5-flash-lite` with `gemini-3.1-flash-lite` / `gemini-3.5-flash` fallback) to produce grounded answers with inline citations and a `Sources` list.
- **Next.js Frontend (`frontend/`)**:
  - Auth pages (`/login`, `/register`), repository import & file explorer (`/dashboard`), **AI Repository Assistant** chat (`AIChatbot.tsx`) showing selected tools and file:line citations, and **Evaluation Dashboard** (`EvaluationDashboard.tsx`).
- **Mandatory Evaluation Suite (`backend/evaluation/`)**:
  - Reproducible **16-question** benchmark covering code understanding, cross-file dependencies, docs/image understanding, SQL/logs, security credentials, insufficient evidence abstention, and prompt injection.

---

## System Architecture

```mermaid
flowchart TD
    U[Developer / UI Prompt] --> API["FastAPI Backend (JWT Auth)"]
    Repo["GitHub URL / ZIP Upload"] --> Loader["Safe Repo Loader & Cleaner"]
    Loader --> Seg{"4-Segment Parsers"}
    Seg --> C["Code Parser (AST / Tree-sitter)"]
    Seg --> D["Document Parser (MD / TXT / PDF)"]
    Seg --> I["Image Parser (SVG / OCR / Vision)"]
    Seg --> L["Log / SQL / Report Parser"]
    C & D & I & L --> Clean["Secret Redaction & Cross-Linking"]
    Clean --> Store["ChromaDB (4 Collections) + chunks.jsonl"]

    API --> Agent["Tool-Selection Agent (Gemini)"]
    Agent --> T1["semantic_search"]
    Agent --> T2["bm25_search"]
    Agent --> T3["dependency_lookup"]
    Agent --> T4["log_search"]
    T1 & T2 & T3 & T4 --> Store
    Store --> TopK["Combine & Deduplicate (Top-K = 6 + Metadata)"]
    TopK --> LLM["Gemini API (gemini-3.5-flash-lite + Fallbacks)"]
    LLM --> Out["Grounded Answer + File:Line Citations"]
```

---

## Project Structure

```text
HCL-Hackathon/
├── backend/
│   ├── main.py                      # FastAPI entrypoint & router registration
│   ├── auth.py                      # Argon2 hashing + JWT auth helpers
│   ├── database.py                  # SQLite SQLAlchemy setup
│   ├── models.py                    # User & Project tables
│   ├── repository.py                # GitHub clone, safe ZIP extraction, file helpers
│   ├── repository_routes.py         # /api/projects/* endpoints & background ingestion
│   ├── file_classifier.py           # File categorization for dashboard explorer
│   ├── chat_routes.py               # POST /api/chat endpoint
│   ├── evaluation_routes.py         # GET /api/evaluation/results & POST /api/evaluation/run
│   ├── requirements.txt             # Python dependencies
│   ├── .env.example                 # Environment variable template (placeholders only)
│   ├── ingestion/                   # 4-segment multimodal ingestion & ChromaDB store
│   │   ├── pipeline.py
│   │   ├── vector_store.py
│   │   ├── linking.py
│   │   ├── code_parser/
│   │   ├── document_parser/
│   │   ├── image_parser/
│   │   └── log_sql_parser/
│   ├── rag/                         # Agentic RAG query pipeline
│   │   ├── gemini_client.py         # Gemini SDK client + model fallback chain
│   │   ├── retrievers.py            # 4 retrieval tools (TOP_K = 6)
│   │   ├── agent.py                 # Prompt -> tool selection agent
│   │   └── pipeline.py              # Context assembly, metadata, citation generation
│   ├── evaluation/                  # 16-question benchmark & recorded reports
│   │   ├── questions.json
│   │   ├── runner.py
│   │   ├── results.json
│   │   └── EVALUATION_REPORT.md
│   └── tests/                       # Pytest unit tests (ingestion + RAG)
├── frontend/
│   ├── app/                         # Next.js App Router (/login, /register, /dashboard)
│   ├── components/
│   │   ├── AuthForm.tsx
│   │   ├── AIChatbot.tsx            # Chat UI with selected tools & file:line citations
│   │   └── EvaluationDashboard.tsx  # Live evaluation metrics & per-test results
│   ├── lib/api.ts                   # JWT-authenticated API helper
│   └── package.json
└── README.md
```

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend & API | Python 3.12, FastAPI, Uvicorn, SQLAlchemy, SQLite |
| Authentication | JWT (`PyJWT`), Argon2 (`pwdlib[argon2]`) |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS |
| Ingestion & Parsing | Python `ast`, `tree-sitter`, `pymupdf`, `sqlglot`, `defusedxml`, `Pillow` |
| Vector DB & Embeddings | `chromadb` (`all-MiniLM-L6-v2` local ONNX embeddings) + `chunks.jsonl` |
| Retrieval Methods | Semantic Search (ChromaDB), BM25, Dependency Lookup, Log Search |
| LLM | Google Gemini API via `google-genai` (`gemini-3.5-flash-lite` + fallbacks) |
| Testing & Evaluation | `pytest` + custom reproducible evaluation runner (`backend/evaluation/runner.py`) |

---

## Target Benchmark Repository

- **Repository:** `finnowell-platform` — B2B Business Lending Platform
- **GitHub URL:** https://github.com/Arafat-Ahmad-Sheikh/finnowell-platform.git
- **License Note:** Public open-source repository on GitHub (no separate `LICENSE` file in the repo root; cloned dynamically at runtime and not redistributed inside this submission).
- **Selection Rationale:** Contains realistic full-stack Next.js TypeScript source code, NextAuth authentication & middleware, Prisma PostgreSQL SQL migrations (`User`, `Business`, `LoanApplication`, `Document`), API route handlers, Cloudinary upload logic, README documentation, and image assets (`public/images/hero-background.jpg`) for cross-modal testing.

---

## How to Run the Project

### Prerequisites
- Python 3.12+
- Node.js 20+ and npm
- Git
- A Google Gemini API key (`GEMINI_API_KEY`)

### 1. Clone & Configure Backend

```powershell
git clone https://github.com/rohitkumarmourya-maker/HCL-Hackathon.git
cd HCL-Hackathon\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `backend\.env` from `backend\.env.example`:

```powershell
Copy-Item .env.example .env
```

Generate a JWT `SECRET_KEY`:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Update `backend\.env` with your generated `SECRET_KEY` and `GEMINI_API_KEY`:

```env
SECRET_KEY=<generated_hex_secret>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
FRONTEND_URL=http://localhost:3000
CODESENSE_EMBEDDINGS=local
GEMINI_API_KEY=<your_gemini_api_key>
GEMINI_MODEL=gemini-3.5-flash-lite
CODESENSE_IMAGE_VISION=false
GEMINI_VISION_MODEL=gemini-3.5-flash
```

Start the FastAPI server:

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

- **Backend API:** http://127.0.0.1:8000
- **Swagger Docs:** http://127.0.0.1:8000/docs

### 2. Start Frontend

Open a second terminal:

```powershell
cd HCL-Hackathon\frontend
npm install
npm run dev
```

- **Frontend Web App:** http://localhost:3000

### 3. Run Tests

```powershell
cd HCL-Hackathon\backend
.\.venv\Scripts\python.exe -m pytest -q
```

---

## API Endpoints & Examples

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Register a new user |
| `POST` | `/api/auth/login` | Public | Authenticate and receive JWT token |
| `GET` | `/api/auth/me` | JWT | Get logged-in user profile |
| `POST` | `/api/projects/github` | JWT | Clone public GitHub repo & start background ingestion |
| `POST` | `/api/projects/upload` | JWT | Upload ZIP archive & start background ingestion |
| `GET` | `/api/projects` | JWT | List user's imported repositories |
| `GET` | `/api/projects/{project_id}` | JWT | Get project details |
| `GET` | `/api/projects/{project_id}/status` | JWT | Get ingestion status (`running`, `ready`, `failed`) |
| `POST` | `/api/projects/{project_id}/ingest` | JWT | Re-trigger repository ingestion |
| `GET` | `/api/projects/{project_id}/files` | JWT | List classified repository files |
| `GET` | `/api/projects/{project_id}/preview` | JWT | Preview file content or image |
| `POST` | `/api/chat` | JWT | Run Agentic RAG (`top_k=6`) and return grounded answer + citations |
| `GET` | `/api/evaluation/results` | JWT | Retrieve recorded 16-question benchmark results |
| `POST` | `/api/evaluation/run` | JWT | Execute live evaluation suite and update reports |

### Example `POST /api/chat` Request & Response

Request:
```json
{
  "repo_id": "3d85fa2b-c6b0-4a32-b9da-9f19f16a9750",
  "prompt": "How does user authentication work?",
  "top_k": 6
}
```

Response:
```json
{
  "answer": "User authentication uses NextAuth CredentialsProvider in src/lib/auth.ts...",
  "selected_tools": ["semantic_search"],
  "context_count": 6,
  "citations": [
    {
      "id": "code-c6bdc4ecea064503",
      "location": "src/lib/auth.ts:17-31",
      "path": "src/lib/auth.ts",
      "start_line": 17,
      "end_line": 31,
      "segment": "code",
      "symbol": "authorize",
      "tool": "semantic_search",
      "score": 0.6842
    }
  ]
}
```

---

## Evaluation & Recorded Results

The mandatory evaluation suite is reproducible via:

```powershell
cd HCL-Hackathon\backend
.\.venv\Scripts\python.exe -m evaluation.runner
```

If no local repository is indexed yet, `runner.py` automatically clones and indexes `https://github.com/Arafat-Ahmad-Sheikh/finnowell-platform.git` and writes results to:
- [backend/evaluation/results.json](backend/evaluation/results.json)
- [backend/evaluation/EVALUATION_REPORT.md](backend/evaluation/EVALUATION_REPORT.md)

### Latest Recorded Live Run (`2026-12-07T10:16:11Z`, 16 Questions, `top_k = 6`)

| Metric | Result |
|---|---|
| **Answer Accuracy** | `13/16` (`81.2%`) |
| **Retrieval Accuracy (Hit@6)** | `14/16` (`87.5%`) |
| **Citation Accuracy** | `13/16` (`81.2%`) |
| **Average Response Time** | `8.0s` |

Full per-question prompts, expected answers, selected tools, retrieved top-6 locations, actual Gemini responses, and failure analyses are recorded in [backend/evaluation/EVALUATION_REPORT.md](backend/evaluation/EVALUATION_REPORT.md).

---

## Design Decisions, Security & Limitations

### Security Controls
- **Untrusted Repository Content**: Prompt-injection phrases are flagged during ingestion (`injection_suspect`) and the LLM system prompt instructs Gemini to treat all repository content as untrusted data.
- **No Automatic Code Execution**: Imported repository code and LLM-generated snippets are never executed.
- **Secret Redaction & Env Hygiene**: Common credentials/tokens (`password`, `api_key`, AWS `AKIA...`, GitHub `ghp_...`) are redacted during chunking; `.env`, local DBs, and indexed `backend/data/` are excluded via `.gitignore`.
- **ZIP & Upload Validation**: Enforces `.zip` checks, 50 MB size limit, and zip-slip path-traversal blocking.

### Documented Limitations
1. **Image Vision Off by Default (`CODESENSE_IMAGE_VISION=false`)**: Raster images (e.g., `public/images/hero-background.jpg`) index dimensions and filename metadata unless Gemini Vision is enabled, so visual scene questions trigger an abstention.
2. **Runtime Logs Absence**: Repositories with SQL migrations in `logs_sql` but no runtime `.log` files cannot answer runtime stack-trace queries.
3. **Top-6 Single-Turn Retrieval Budget**: Broad multi-file questions spanning more than 6 chunks may miss secondary files (as seen in `Q06` in the recorded evaluation report).
4. **Upstream Model Demand Spikes**: Standard Gemini Flash models can occasionally return transient `503`/`504` errors under load; `gemini_client.py` mitigates this with a fast 25s timeout, retry, and automatic fallback across `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-3.5-flash`.

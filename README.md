
# CodeSense – Multimodal Agentic RAG Software Engineering Assistant

CodeSense is an AI-powered software engineering assistant that helps developers understand software repositories, explore code, investigate errors and generate evidence-based insights using Multimodal Agentic RAG.

## Key Features

- User registration and login using JWT authentication.
- Repository import through GitHub URL or ZIP upload.
- Automatic file extraction and classification into:
  - Code files
  - Documents
  - Images and diagrams
  - Logs, SQL and test reports
- Repository dashboard with file search and previews.
- AI repository assistant with evidence-based answers.
- Hybrid retrieval using semantic and keyword search.
- Dependency, error and security analysis.
- Evaluation dashboard with 15 benchmark questions.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, Next.js, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI |
| Authentication | JWT |
| Database | SQLite |
| Code Parsing | Python AST, Tree-sitter |
| Retrieval | ChromaDB, BM25, NetworkX |
| AI | Agentic RAG, LLM, Vision Model |
| Evaluation | Custom evaluation script |

## Project Structure

```text
HCL-Hackathon/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   └── package.json
└── README.md
```

## Local Setup

### Prerequisites

- Python 3.12
- Node.js 20.9 or newer
- Git
- VS Code (optional)

### 1. Clone the Repository

```bash
git clone https://github.com/rohitkumarmourya-maker/HCL-Hackathon.git
cd HCL-Hackathon
```

### 2. Start the Backend

Open the first terminal:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a `.env` file inside the `backend` folder.

Configure the required environment variables according to the backend configuration. Generate a JWT secret using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Add the generated secret to the appropriate variable in `.env`. Configure any additional API keys required by the AI modules.

Start the backend server:

```bash
uvicorn main:app --reload --port 8000
```

Backend URL: http://127.0.0.1:8000

Swagger API Documentation: http://127.0.0.1:8000/docs

### 3. Start the Frontend

Open a second terminal from the project root:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: http://localhost:3000

Keep both terminals running while using the application.

## How to Use

1. Open the frontend URL.
2. Register a new account and log in.
3. Import a public GitHub repository or upload a ZIP file.
4. View the classified repository files.
5. Search and preview files using the Repository Explorer.
6. Access the AI Assistant and Evaluation tabs.

## System Workflow

```text
Login / Registration
        ↓
GitHub URL / ZIP Upload
        ↓
Repository Extraction
        ↓
File Classification
        ↓
Multimodal Processing
        ↓
Indexing and Hybrid Retrieval
        ↓
Agentic RAG
        ↓
Evidence-Based Answers
        ↓
Evaluation
```

## Evaluation

The system is designed to be evaluated using 15 benchmark questions covering code understanding, multimodal reasoning, dependency analysis and error investigation.

Metrics include answer accuracy, citation accuracy, retrieval accuracy and response time.

## Current Development Status

Authentication, repository extraction, file classification,
dashboard and supported file previews are implemented.

AI retrieval, chatbot backend and evaluation integration
are under development.

## Security

- JWT-protected API endpoints.
- ZIP and repository file validation.
- Environment variables for credentials.
- Repository code is not executed automatically.
- Never commit `.env`, `venv`, `node_modules` or local databases.

---

CodeSense – Making Software Repositories Understandable Through AI.

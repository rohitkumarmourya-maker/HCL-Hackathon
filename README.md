# CodeSense – Multimodal Agentic RAG AI Software Engineering Assistant

**CodeSense** is an AI-powered software engineering assistant that uses **Multimodal Agentic Retrieval-Augmented Generation (RAG)** to understand, analyse, and investigate software repositories.

It enables developers to explore unfamiliar codebases, understand application architecture, trace dependencies, investigate errors, and generate actionable engineering insights using AI.

Unlike traditional RAG systems, CodeSense uses an agentic workflow that can plan investigations, select appropriate retrieval strategies, and interact with specialised tools to produce accurate, context-aware, and evidence-grounded responses.

---

## 🚀 Key Features

- **Repository Ingestion:** Accept public GitHub repository URLs and ZIP uploads.
- **Code Understanding:** Analyse source code, functions, classes, imports, and module relationships.
- **Multimodal Processing:** Understand architecture diagrams, workflow diagrams, screenshots, PDFs, API specifications, and other technical artefacts.
- **Agentic RAG:** Dynamically plan investigations and select appropriate tools and retrieval strategies.
- **Hybrid Retrieval:** Combine semantic search, keyword search, and metadata-based retrieval.
- **Evidence-Grounded Answers:** Provide answers supported by repository file paths, line references, and relevant documentation.
- **Dependency Analysis:** Identify relationships between modules and assess the potential impact of code changes.
- **Error Investigation:** Analyse application logs and test reports alongside relevant source code.
- **Security Analysis:** Identify potential security issues and explain supporting evidence.
- **Test Generation:** Suggest unit tests for selected functions or modules.
- **Repository Evaluation:** Evaluate retrieval quality, answer correctness, groundedness, and citation accuracy.

---

## 🏗️ System Architecture

CodeSense follows a modular architecture consisting of repository ingestion, multimodal processing, indexing, agent orchestration, retrieval, and response generation.

### Overall Workflow

```text
       User Input
           |
     +-----+------+
     |            |
 GitHub URL    ZIP Upload
     |            |
     +------+-----+
            |
   Repository Ingestion
            |
   File Type Detection
            |
   +--------+---------+
   |        |         |
 Source   Documents  Images/
 Code     & Logs     Diagrams
   |        |         |
   +--------+---------+
            |
    Processing & Parsing
            |
    Chunking & Embeddings
            |
    Indexing & Metadata
            |
    Vector / Keyword Search
            |
      Agentic RAG Engine
            |
    Tool Selection & Planning
            |
    +-------+--------+
    |       |        |
   Code   Document  Vision
 Analysis Search   Analysis
    |       |        |
    +-------+--------+
            |
       LLM Reasoning
            |
    Evidence Verification
            |
      Final Response
            |
    Developer Interface
```

### Core Components

| Component | Responsibility |
|---|---|
| Repository Ingestion | Retrieves and extracts repository contents |
| Multimodal Processing | Processes code, documents, diagrams, and screenshots |
| Indexing Engine | Generates embeddings and stores searchable information |
| Retrieval Engine | Finds relevant information using multiple search techniques |
| Agentic Workflow | Plans investigations and invokes appropriate tools |
| LLM Engine | Analyses retrieved context and generates responses |
| Evaluation Module | Measures retrieval and answer quality |

---

## 🛠️ Technology Stack

The following technologies are proposed for the implementation. Update this section according to the final technologies used.

| Layer | Technology |
|---|---|
| Programming Language | Python |
| Backend | FastAPI / Flask |
| Frontend | Streamlit / React |
| Agent Orchestration | LangGraph / LangChain |
| Language Model | Hosted or Open-Weight LLM |
| Embedding Model | Sentence Transformers |
| Vector Database | FAISS / ChromaDB |
| Code Parsing | Python AST / Tree-sitter |
| Document Processing | PyMuPDF |
| Image Understanding | Vision-Language Model |
| Evaluation | RAGAS / DeepEval / Custom Scripts |
| Version Control | Git and GitHub |

---

## 📂 Project Structure

```text
CodeSense/
│
├── backend/
│   ├── main.py
│   ├── routes/
│   │   ├── repository.py
│   │   ├── chat.py
│   │   ├── analyze.py
│   │   └── tests.py
│   │
│   └── services/
│       ├── ingestion.py
│       ├── parser.py
│       ├── embeddings.py
│       ├── retrieval.py
│       └── evaluation.py
│
├── agents/
│   ├── orchestrator.py
│   ├── code_agent.py
│   ├── document_agent.py
│   └── vision_agent.py
│
├── frontend/
│   └── app.py
│
├── data/
│   └── indexes/
│
├── evaluation/
│   ├── questions.json
│   ├── results.json
│   └── evaluate.py
│
├── tests/
│
├── docs/
│   └── architecture.png
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

*Note: This is a suggested structure. Modify it to match the actual implementation.*

---

## ⚙️ Installation and Setup

### 1. Clone the Project

```bash
git clone <YOUR_PROJECT_GITHUB_URL>
cd CodeSense
```

### 2. Create a Virtual Environment

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root and configure the required credentials.

```env
LLM_API_KEY=your_api_key
EMBEDDING_MODEL=your_embedding_model
VECTOR_DB_PATH=./data/indexes
SECRET_KEY=your_secret_key
```

Use `.env.example` as a template. Never commit actual API keys or credentials.

### 5. Run the Backend

```bash
uvicorn backend.main:app --reload
```

### 6. Run the Frontend

```bash
streamlit run frontend/app.py
```

*Update the commands according to your final application structure.*

---

## 🔌 API Endpoints

The backend is designed around the following core REST API endpoints.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/repository/ingest` | Ingest a GitHub repository or ZIP archive |
| GET | `/api/repository/{repo_id}/status` | Check ingestion and indexing status |
| POST | `/api/chat` | Ask questions about a repository |
| POST | `/api/analyze` | Perform targeted engineering analysis |
| POST | `/api/generate-tests` | Generate suggested unit tests |

API documentation can be accessed through Swagger UI when the FastAPI server is running:

```text
http://localhost:8000/docs
```

---

## 💡 Example Use Cases

### 1. Codebase Understanding

**Question:** Explain the authentication mechanism used in this repository.

**Expected Output:** An explanation of the authentication flow, relevant functions, modules, and file references.

### 2. Architecture-to-Code Mapping

**Question:** Which source files implement the components shown in the architecture diagram?

**Expected Output:** A mapping between visual architecture components and corresponding source-code modules.

### 3. Error Investigation

**Question:** Investigate this application error using the logs and source code.

**Expected Output:** Relevant log entries, potentially affected functions, supporting code references, and possible explanations.

### 4. Dependency Impact Analysis

**Question:** What components might be affected if this function is modified?

**Expected Output:** Related modules, dependencies, and potentially impacted functionality.

### 5. Security Analysis

**Question:** Identify potentially unsafe implementation patterns in this repository.

**Expected Output:** Potential security concerns with supporting code evidence and suggested improvements.

### 6. Unit Test Generation

**Question:** Generate unit tests for the selected function.

**Expected Output:** Suggested test cases covering expected behaviour and relevant edge cases, presented for developer review.

---

## 📊 Evaluation

Evaluation is an essential part of CodeSense.

The implementation will be tested using a minimum of **15 test questions**, covering:

- Code understanding and retrieval.
- Cross-file dependency analysis.
- Multimodal reasoning.
- Log-based error investigation.
- Security analysis.
- Insufficient-evidence handling.
- Prompt-injection resistance.

### Evaluation Metrics

| Metric | Purpose |
|---|---|
| Recall@K | Measures relevant evidence retrieval |
| Precision@K | Measures retrieval relevance |
| MRR | Evaluates the ranking of relevant results |
| Answer Quality | Measures correctness and completeness |
| Groundedness | Checks whether answers are supported by evidence |
| Citation Accuracy | Verifies file paths and line references |
| Multimodal Accuracy | Evaluates visual and cross-modal reasoning |
| Robustness | Tests handling of unsafe and insufficient inputs |

Evaluation results, expected evidence, actual responses, and identified limitations will be documented in the `evaluation/` directory.

---

## 🔐 Security Considerations

CodeSense follows basic security and responsible engineering practices:

- Repository files and uploaded documents are treated as untrusted input.
- Uploaded ZIP archives are validated before extraction.
- Passwords are stored using secure salted hashing.
- Protected API endpoints require authentication.
- API credentials and signing keys are maintained through environment variables.
- Repository code and AI-generated code are not executed automatically.
- Prompt-injection attempts within repository content are considered during testing.
- Private credentials and sensitive information must not be exposed.

---

## 📌 Project Objectives

The primary objectives of CodeSense are to:

1. Simplify the exploration of unfamiliar software repositories.
2. Improve code understanding through AI-powered retrieval.
3. Connect information across source code, documentation, diagrams, and logs.
4. Enable multi-step engineering investigations through autonomous agents.
5. Generate reliable, explainable, and evidence-supported engineering insights.
6. Evaluate the effectiveness and reliability of AI-driven software engineering assistance.

---

## 👥 Team Members

| Name | Role |
|---|---|
| Member 1 | To be updated |
| Member 2 | To be updated |
| Member 3 | To be updated |
| Member 4 | To be updated |

---

## 📚 References

- [LangChain Documentation](https://python.langchain.com/docs/introduction/)
- [LangGraph Documentation](https://docs.langchain.com/oss/python/langgraph/overview)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Sentence Transformers](https://www.sbert.net/)
- [FAISS Documentation](https://faiss.ai/)
- [RAGAS Documentation](https://docs.ragas.io/)

---

## 📄 License

This project is developed as part of an AI/software engineering hackathon.

The project source code and its dependencies will be distributed under the licence specified in this repository. The selected third-party software repository retains its own original licence and attribution requirements.

---

**CodeSense – Making Software Repositories Understandable Through AI.**

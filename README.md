# CodeSense – Multimodal Agentic RAG AI Software Engineering Assistant

**CodeSense** is an AI-powered software engineering assistant that uses **Multimodal Agentic Retrieval-Augmented Generation (RAG)** to understand, analyse, and investigate software repositories.

It enables developers to explore unfamiliar codebases, understand application architecture, trace dependencies, investigate errors, and generate actionable engineering insights using AI.

## 🚀 Key Features

- Repository Ingestion through GitHub URLs and ZIP uploads.
- Code Understanding and analysis.
- Multimodal Processing of architecture diagrams, screenshots, PDFs and documents.
- Agentic RAG with dynamic planning and tool selection.
- Hybrid Retrieval using semantic and keyword search.
- Evidence-Grounded Answers with file paths and line references.
- Dependency Analysis and impact assessment.
- Error Investigation.
- Security Analysis.
- Automated Test Generation.
- Repository Evaluation.

## 🏗️ System Architecture

CodeSense follows a modular architecture consisting of repository ingestion, multimodal processing, indexing, agent orchestration, retrieval, and response generation.

### Overall Workflow

```text
User Input
    |
GitHub URL / ZIP Upload
    |
Repository Ingestion
    |
File Type Detection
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
Code / Document / Vision Analysis
    |
LLM Reasoning
    |
Evidence Verification
    |
Final Response
```

## 🛠️ Technology Stack

The following technologies are proposed for implementation. Update according to the final implementation.

| Layer | Technology |
|---|---|
| Programming Language | Python |
| Backend | FastAPI / Flask |
| Frontend | React |
| Agent Orchestration | LangGraph / LangChain |
| Language Model | Hosted or Open-Weight LLM |
| Embedding Model | Sentence Transformers |
| Vector Database | FAISS / ChromaDB |
| Code Parsing | Python AST / Tree-sitter |
| Document Processing | PyMuPDF |
| Image Understanding | Vision-Language Model |
| Evaluation | RAGAS / DeepEval |

## 💻 Frontend – React

The project includes a responsive React-based frontend prototype.

### Frontend Features
- Overview dashboard and workspace metrics.
- Add repository modal with GitHub URL input and ZIP selection.
- AI assistant chat with sample responses and evidence explorer.
- Repository list and code analysis.
- Multimodal explorer.
- Dependency map.
- Security review.
- Test generation.
- Evaluation centre.
- Responsive sidebar and mobile layout.

### Run the Frontend Locally

**Prerequisites:** Node.js 18 or newer.

```bash
cd CodeSense_UI_React
npm install
npm run dev
```

Open the local URL printed by Vite, usually:

`http://localhost:5173/`

### Production Build

```bash
npm run build
npm run preview
```

**Note:** The current frontend uses sample data. Backend APIs need to be connected to enable actual repository ingestion, AI chat, analysis and test generation.

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/repository/ingest` | Ingest GitHub repository or ZIP |
| GET | `/api/repository/{repo_id}/status` | Check ingestion status |
| POST | `/api/chat` | Ask questions about a repository |
| POST | `/api/analyze` | Perform engineering analysis |
| POST | `/api/generate-tests` | Generate suggested unit tests |

## 📊 Evaluation

The implementation will be tested using a minimum of 15 test questions covering code understanding, cross-file dependency analysis, multimodal reasoning, error investigation, security analysis, insufficient-evidence handling and prompt-injection resistance.

### Evaluation Metrics

- Recall@K
- Precision@K
- Mean Reciprocal Rank (MRR)
- Answer Quality
- Groundedness
- Citation Accuracy
- Multimodal Accuracy
- Robustness

## 🔐 Security Considerations

- Repository files and uploaded documents are treated as untrusted input.
- Uploaded ZIP archives are validated before extraction.
- API credentials are maintained through environment variables.
- Protected API endpoints require authentication.
- Repository code and AI-generated code are not executed automatically.
- Prompt-injection attempts are considered during testing.

## 👥 Team Members

Update this section with the actual team members and their roles.

## 📚 References

- [LangChain Documentation](https://python.langchain.com/docs/introduction/)
- [LangGraph Documentation](https://docs.langchain.com/oss/python/langgraph/overview)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
- [Sentence Transformers](https://www.sbert.net/)
- [FAISS Documentation](https://faiss.ai/)
- [RAGAS Documentation](https://docs.ragas.io/)

---

**CodeSense – Making Software Repositories Understandable Through AI.**
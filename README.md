# CodeSense UI

A responsive React frontend prototype for **CodeSense — Multimodal Agentic RAG AI Software Engineering Assistant**. The visual direction is inspired by enterprise technology websites such as HCLTech: clean white surfaces, deep navy, confident typography, and blue accents. This is an original CodeSense interface, not an HCLTech template.

## Features
- Overview dashboard and workspace metrics
- Add repository modal with GitHub URL input and ZIP selection
- AI assistant chat with sample responses and evidence explorer
- Repository list, code analysis, multimodal explorer
- Dependency map, security review, test generation, evaluation centre
- Responsive sidebar and mobile layout

## Run locally

Requires Node.js 18 or newer.

```bash
npm install
npm run dev
```

Open the local URL printed by Vite (usually http://localhost:5173).

To create a production build:

```bash
npm run build
npm run preview
```

## Backend integration

The current UI uses sample data. Connect these actions to your backend:

| UI action | Suggested API |
|---|---|
| Connect GitHub / ZIP | `POST /api/repository/ingest` |
| Show ingestion status | `GET /api/repository/{repo_id}/status` |
| Send chat question | `POST /api/chat` |
| Run engineering analysis | `POST /api/analyze` |
| Generate suggested tests | `POST /api/generate-tests` |

Replace sample metrics, chat responses, evidence snippets, and scan results with API responses. Add authentication token handling before using protected endpoints.

## Project structure

```text
codesense-ui/
├── index.html
├── package.json
└── src/
    ├── main.jsx
    └── styles.css
```

## Notes
- The chat response and code evidence shown are illustrative UI data, not verified analysis of a real repository.
- ZIP selection currently demonstrates the upload interaction only; wire it to the ingestion API.
- The UI does not execute repository code or generated tests.

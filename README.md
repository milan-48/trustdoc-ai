# TrustDoc AI

A proof-of-concept Version-Aware Retrieval-Augmented Generation (RAG) assistant for trust documents, built as an academic LLM final project.

## Problem Statement

Trust agreements change over time through amendments and full restatements. A bank trust officer answering a question such as "Who is the current trustee?" or "What did this provision say in 2010?" has to work out which document version applies and which provisions were replaced. TrustDoc AI aims to retrieve answers from trust agreements, amendments, and restated agreements while accounting for which version of each provision is in effect.

The initial dataset is publicly available Hubbell Incorporated trust documents from SEC filings:

- Original Trust Agreement (2005)
- First Amendment (2007)
- Second Amendment (2012)
- Amended and Restated Trust Agreement (2015)

TrustDoc AI is an informational assistant, not a legal advisor.

The application contains no document-specific logic. When the documents are indexed, the local LLM reads each PDF and extracts its type (original, amendment, restatement), title, dates, the agreement it changes and, for amendments, what each instruction adds, modifies or deletes. Every extracted value is checked against the document text. The revisions used by Version-Aware RAG are built from this metadata with three generic operations. See `docs/architecture.md`.

## Technology Stack

| Layer    | Technology                                                    |
| -------- | ------------------------------------------------------------- |
| Frontend | Next.js 16 (App Router), JavaScript, Ant Design 6, native `fetch` |
| Backend  | Python 3.13, FastAPI, Pydantic, pydantic-settings, HTTPX, Uvicorn |
| Documents | PyMuPDF (PDF text extraction), LangChain `RecursiveCharacterTextSplitter` (chunking with overlap), ChromaDB (local persistent vector store, cosine similarity; raw and revision collections) |
| LLM      | Ollama (local) through LangChain (`OllamaLLM`, `OllamaEmbeddings`, `PromptTemplate`): `qwen2.5:3b` for generation, `nomic-embed-text` for embeddings |

## Folder Structure

```text
trustdoc-ai/
├── CLAUDE.md              # Development rules for this project
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── src/
│   │   ├── main.py        # FastAPI app, CORS, router registration
│   │   ├── config/        # Centralized settings (environment variables)
│   │   ├── routes/        # API endpoints
│   │   ├── controllers/   # Request orchestration
│   │   ├── services/      # Business logic
│   │   ├── repositories/  # Data persistence and retrieval
│   │   ├── schemas/       # Pydantic models
│   │   ├── prompts/       # Prompt templates (RAG, no-context, metadata extraction)
│   │   └── utils/         # Reusable helpers
│   ├── data/          # Generated: cleaned text, catalog.json, chunk exports, ChromaDB store (git-ignored)
│   └── tests/
├── frontend/
│   ├── .env.example
│   ├── jsconfig.json      # Import alias (@/* → src/*)
│   └── src/
│       ├── app/           # App Router pages and layout
│       ├── components/    # Reusable UI components
│       ├── services/      # Backend API communication
│       ├── hooks/         # React hooks
│       └── utils/
├── dataset/hubbell/       # Original Hubbell trust PDFs (unmodified) and manifest.json (file list only)
├── evaluation/            # questions.json, run_evaluation.py, results/
└── docs/
```

## Prerequisites

- Python 3.11 or later (developed with 3.13)
- Node.js 20.9 or later and npm (developed with Node.js 22)
- [Ollama](https://ollama.com) running locally at `http://127.0.0.1:11434` with both models installed:

  ```bash
  ollama pull qwen2.5:3b
  ollama pull nomic-embed-text
  ```

## Backend Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Start the backend (http://127.0.0.1:8000):

```bash
python -m src.main
```

Check it:

```bash
curl http://127.0.0.1:8000/api/health
# {"success":true,"message":"TrustDoc AI backend is running","data":null}

curl http://127.0.0.1:8000/api/ollama/status
curl -X POST http://127.0.0.1:8000/api/ollama/generate \
  -H "Content-Type: application/json" -d '{"prompt": "What is a trust agreement?"}'
curl -X POST http://127.0.0.1:8000/api/ollama/embed \
  -H "Content-Type: application/json" -d '{"text": "The trustee manages the trust assets."}'
```

Index the dataset and inspect the result (indexing takes about 15–20 s, of which about 10 s is LLM metadata extraction):

```bash
curl -X POST http://127.0.0.1:8000/api/documents/index
curl http://127.0.0.1:8000/api/documents          # extracted type, dates, relationships, instructions
curl http://127.0.0.1:8000/api/chat/options       # revisions derived from the documents
curl http://127.0.0.1:8000/api/documents/hubbell-2015-restatement/chunks
```

Ask a question (modes: `without_rag`, `standard_rag`, `version_aware_rag`; `revision` is one of the numbers from `/api/chat/options`, default the latest):

```bash
curl -X POST http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" \
  -d '{"question": "What is the voting power threshold under Section 6.2?", "mode": "version_aware_rag", "revision": 1}'
```

All responses use the envelope `{"success": bool, "message": str, "data": ...}`. Ollama settings (models, context length, output limit, threads, temperature, keep-alive, timeout) and chunking settings (`CHUNK_SIZE`, `CHUNK_OVERLAP`) are configured in `backend/.env`.

## Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
```

Start the frontend (http://localhost:3000):

```bash
npm run dev
```

Pages:

- `/`: chat-style conversation. Revision selector (filled from the backend after indexing, default the latest available revision) and mode selector (default Version-Aware RAG) above the thread; composer at the bottom (Enter sends, Shift+Enter adds a line) with a **Compare all modes** switch that runs the three modes one after another and shows them side by side. Answers show `[S1]` citation chips (hover for section and PDF pages; click to open the original PDF page with the cited passage highlighted in yellow and the closest wording to the answer in orange), a sources row, response time and a **Retrieval details** drawer (timings, token counts, version resolution, retrieved chunks with cosine similarity). The conversation is kept in memory only; each question is answered independently.
- `/documents`: document table with the extracted metadata (expand a row for amendment instructions, their status and any warnings), **Index Documents** button, chunk viewer.
- `/status`: backend and Ollama connection status.

All pages share a sidebar (New chat, navigation, Settings). Settings switches the appearance between System, Light and Dark; the antd theme lives in `frontend/src/theme/themeConfig.js`.

Index the documents once (Documents page or `POST /api/documents/index`) before asking questions.

Production build:

```bash
npm run build
npm start
```

## Evaluation

```bash
backend/.venv/bin/python evaluation/run_evaluation.py
```

Sends the 16 evaluation questions and 12 test scenarios in `evaluation/questions.json` to `POST /api/chat` in all three modes (only the questions; expected answers are for grading by hand) and saves the raw responses in `evaluation/results/`. Graded results: `docs/evaluation.md`.

## Current Implementation Status

Implemented:

- FastAPI backend with centralized settings and CORS for the local frontend
- `GET /api/health` endpoint
- Local Ollama integration through LangChain (`langchain-ollama`), with one inference request at a time; LangSmith tracing forced off
- Ollama test endpoints:
  - `GET /api/ollama/status`: Ollama reachability and whether the configured models are installed
  - `POST /api/ollama/generate` with `{"prompt": "..."}`: non-streaming generation with `qwen2.5:3b`
  - `POST /api/ollama/embed` with `{"text": "..."}`: 768-dimensional embedding with `nomic-embed-text`
- Document ingestion and vector storage:
  - `dataset/hubbell/manifest.json`: the list of input files (IDs, filenames, source URLs), the trust name and example questions; no extracted facts
  - PyMuPDF extraction with removal of browser headers/footers, EDGAR/SGML lines and filing page numbers; sentences split by filing page breaks are rejoined
  - Privacy: addresses in notary "resides at …;" clauses are redacted before anything is stored, embedded or sent to the LLM
  - LLM metadata extraction (`qwen2.5:3b`, JSON mode): document type, title, signing and effective dates, the agreement each document changes, and the action and target section of every amendment instruction, each validated against the document text; unverifiable values are reported as warnings
  - Section labels for every paragraph (sections, definitions, exhibits, amendment instructions)
  - LangChain `RecursiveCharacterTextSplitter` chunking (`CHUNK_SIZE` 1500, `CHUNK_OVERLAP` 200 characters) with per-chunk provenance (documents, sections, PDF pages)
  - Batched embeddings with `nomic-embed-text` via `OllamaEmbeddings` (`search_document: ` prefix; input length checked so it cannot be truncated)
  - ChromaDB persistent collections (cosine) at `backend/data/chroma`
  - Inspection files in `backend/data/processed/`: cleaned text per document, `catalog.json`, `chunks.json`, `revision_chunks.json`, `index_report.json`
  - Endpoints: `GET /api/documents`, `POST /api/documents/index`, `GET /api/documents/{document_id}/chunks`, `POST /api/documents/source-pages`
- Revisions in a separate ChromaDB collection, derived from the extracted metadata: signing-date order; an original or restatement starts a new base text; amendments are applied with three generic operations (add section, delete section/subsection, replace the paragraphs that new text corresponds to); each revision's full text is then split with the same LangChain splitter, with per-passage provenance
- Three answer modes through `POST /api/chat`: Without RAG, Standard RAG (all document chunks), Version-Aware RAG (revision-filtered retrieval); `GET /api/chat/options` for the revisions and example questions
- Grounded prompts with `[S1]` source identifiers, citation validation against supplied sources
- Chat page with Compare All Modes; Documents page with extracted metadata and chunk viewer
- Evaluation runner and hand-graded results (`docs/evaluation.md`)

See `docs/architecture.md` for the implementation and `docs/system-flow.md` for a step-by-step walkthrough.

Not yet implemented:

- Historical effective-date interpretation
- Chat history, uploads, authentication

Note: "version" (revision order) is the signing-date order of the documents in this dataset. The latest available document (2015) is not necessarily the trust agreement currently in force.

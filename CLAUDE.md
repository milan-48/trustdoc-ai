# TrustDoc AI – Development Instructions

TrustDoc AI is an academic proof-of-concept that helps bank trust officers retrieve information from trust agreements, amendments, and restated agreements using Version-Aware Retrieval-Augmented Generation (RAG). The initial dataset is publicly available Hubbell Incorporated trust documents from SEC filings.

This is an academic POC, not a production application. Keep everything simple, readable, and easy to explain. Work incrementally, one feature at a time.

## Current Status

- Implemented: FastAPI backend with `GET /api/health`, standardized API responses and error handling, local Ollama integration, document ingestion (file manifest, PDF extraction, residential-address redaction, section labels, LLM metadata and amendment extraction with validation, LangChain chunking and embeddings, ChromaDB raw collection), revision snapshots derived from the extracted metadata (revision collection), retrieval, Without RAG / Standard RAG / Version-Aware RAG via `POST /api/chat`, chat options from the backend, chat page with Compare All Modes, Documents page with extracted metadata and chunk viewer, Status page, evaluation runner (`evaluation/run_evaluation.py`) with hand-graded results.
- Not yet implemented (do not start without explicit instructions): historical effective-date interpretation, chat history, file uploads or other document management, authentication, PPT and research paper.
- Implementation reference: `docs/architecture.md`; step-by-step walkthrough: `docs/system-flow.md`. Evaluation method and recorded results: `docs/evaluation.md` (raw outputs in `evaluation/results/`); test scenarios: `docs/test-scenarios.md`.

## No Dataset-Specific Logic (permanent rule)

Application business logic must not contain dataset-specific conditions, hardcoded amendment actions, fixed section numbers or hardcoded answers. The application must derive relevant information from its input documents.

- Allowed: document-specific information in the input dataset (`dataset/<trust>/manifest.json`: file list, source URLs, trust name, example questions) and in the evaluation dataset (`evaluation/questions.json`, expected answers for human grading only, never read by the backend).
- Allowed: general rules about how trust documents are written (section numbering such as "6.2 Title.", "(a)" subsections, "IN WITNESS WHEREOF", the notary "resides at …;" formula, EDGAR/Chrome print layout), prompt templates, model settings and chunking parameters.
- Not allowed: conditions such as `target_section == "6.2"`, document IDs, filenames, revision counts or labels, legal definitions or answers in backend or frontend code. Document type, dates, relationships, amendment actions, revision order and revision labels come from extraction at indexing time.
- No hardcoded workarounds to make evaluation questions pass.

## Ollama (finalized configuration)

- Installed by the user via Homebrew (`/opt/homebrew/bin/ollama`, version 0.40.19); server at `http://127.0.0.1:11434`, started by the user's own `ollama-start` shell alias (outside this repo). Do not start, stop, or reconfigure the Ollama server from the project.
- Server-level settings reported by the user: `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_CONTEXT_LENGTH=4096`, `OLLAMA_KEEP_ALIVE=1m`.
- Models (installed by the user):
  - Generation: `qwen2.5:3b` (3.1B parameters, Q4_K_M, ~2.2 GB loaded).
  - Embedding: `nomic-embed-text` (137M parameters, F16, 768-dimensional vectors, ~0.34 GB loaded).
- Do not pull, download, or switch models without approval. The backend never pulls models; a missing model is reported as an error.
- Application-side settings live in `backend/.env` and `src/config/settings.py` (no defaults; `.env` is the single source of truth). Never hardcode them elsewhere:

  | Variable | Value | Purpose |
  | --- | --- | --- |
  | `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Local Ollama server |
  | `OLLAMA_GENERATION_MODEL` | `qwen2.5:3b` | Text generation |
  | `OLLAMA_EMBEDDING_MODEL` | `nomic-embed-text` | Embeddings |
  | `OLLAMA_NUM_CTX` | `4096` | Generation context window |
  | `OLLAMA_NUM_PREDICT` | `512` | Max generated tokens |
  | `OLLAMA_NUM_THREAD` | `4` | CPU threads per request |
  | `OLLAMA_TEMPERATURE` | `0` | Deterministic output |
  | `OLLAMA_KEEP_ALIVE` | `1m` | Unload model after 1 minute idle |
  | `OLLAMA_TIMEOUT` | `120` | HTTP timeout in seconds |

### Ollama service (`backend/src/services/ollama_service.py`)

- Uses LangChain's `langchain-ollama` classes: `OllamaLLM` for generation and `OllamaEmbeddings` for embeddings. Only `GET /api/tags` (model listing, which LangChain lacks) is called directly with HTTPX. Do not add LlamaIndex or call Ollama elsewhere.
- Reusable functions: `get_available_models()`, `check_ollama_status()`, `generate_response(prompt)`, `generate_embedding(text)`, `embed_documents(texts)` (one batched request).
- A shared `asyncio.Lock` (`inference_lock`) allows only one inference call (generation or embedding) at a time within the backend process. All future inference must go through these functions so the lock applies.
- LangChain cannot send Ollama's `truncate: false`, and Ollama silently truncates over-long input by default. Replacement checks: embeddings are only sent if `len(text) + 2 <= EMBEDDING_CONTEXT_TOKENS` characters (guaranteed safe: nomic's WordPiece tokens cover at least one character each; 422 otherwise). Generation prompts must fit `OLLAMA_NUM_CTX - OLLAMA_NUM_PREDICT` by the characters ÷ 3 estimate (422 otherwise); this is conservative for this text but not a guarantee. `generate_response` returns `prompt_tokens` / `output_tokens` from Ollama's response.
- `OLLAMA_KEEP_ALIVE` is converted to seconds because `OllamaEmbeddings` only accepts an integer.
- LangSmith tracing is forced off in `config/settings.py` (`LANGSMITH_TRACING=false`, `LANGCHAIN_TRACING_V2=false`), so prompts never leave the machine.
- No automatic retries. Errors map to `AppException`: Ollama unreachable → 503, model not installed → 503, timeout → 504, other Ollama errors → 502, empty input → 422 at the API (400 if a service function is called with empty text).
- `response_time_ms` is the backend's wall-clock time for the Ollama call, measured after acquiring the lock (excludes queue wait; includes model load time on a cold start).
- These settings reduce resource usage but are not hard CPU or memory limits; nothing in the project enforces such limits.

### Ollama API endpoints (for testing the integration)

- `GET /api/ollama/status` → `{accessible, generation_model: {name, installed}, embedding_model: {name, installed}}`. Returns 200 even when Ollama is unreachable (`accessible: false`, `installed: null`).
- `POST /api/ollama/generate` with `{"prompt": "..."}` → `{text, model, prompt_tokens, output_tokens, response_time_ms}`.
- `POST /api/ollama/embed` with `{"text": "..."}` → `{embedding, dimensions, model, response_time_ms}`.

## Document Ingestion and Vector Storage (finalized)

Finalized decisions: PyMuPDF for extraction (custom cleaning), LangChain `RecursiveCharacterTextSplitter` for chunking, LangChain `OllamaEmbeddings` with `nomic-embed-text`, ChromaDB with local persistent storage and cosine similarity (own repository, no `langchain-chroma`), a JSON manifest that only lists the input files, document metadata and amendment actions extracted by the local LLM and validated against the text, revision texts built before splitting. Installed LangChain packages: `langchain-core`, `langchain-text-splitters`, `langchain-ollama` only (no `langchain-community`, `langchain-chroma` or LlamaIndex). Background analysis: `docs/dataset-analysis.md`.

- **Manifest** (`dataset/hubbell/manifest.json`, validated by `DocumentManifest` in `schemas/document_schema.py`): input list only: trust ID and name, documents (`document_id`, `filename`, `source_url`) and `example_questions` for the chat page. It holds no extracted facts (no types, dates, relationships or amendment actions).
- **Extraction** (`services/pdf_service.py`): PyMuPDF text blocks per physical PDF page. Removes the Chrome header/footer (timestamp, title, URL, `n/N` counter; a page without exactly that footer fails loudly), the EDGAR index line, SGML tags, `<PAGE>` markers and printed filing page numbers (only directly before a marker or at the end of a page). The plain-text vs. HTML filing layout is detected from SGML tags in the PDF. Rejoins sentences split by page breaks. Wording, typos and drafting errors are preserved; only line wrapping and whitespace change.
- **Metadata extraction** (`services/extraction_service.py`, prompts in `prompts/extraction_prompts.py`): at indexing time `qwen2.5:3b` (JSON mode, through `ollama_service.generate_response` and its lock) reads each document's opening and "IN WITNESS WHEREOF" part and returns `document_type` (`original` / `amendment` / `restatement`), title, `signed_date`, `effective_date` and `amended_agreement_date`; for amendments it classifies every numbered instruction (`add` / `modify` / `delete` / `none` + target section). Validation: types and actions must be from the allowed sets, dates must be written in the document (found by a generic date pattern), the title must occur in the text (else the filename is shown), a target section must be named in the instruction text (an instruction naming no section is `none`). Unverifiable values are dropped and reported as warnings; never guessed. Unknown values stay `null` (e.g. effective dates that are only "as of the date first above written").
  - Relationships: an amendment/restatement is linked to the document whose signing date equals its `amended_agreement_date`.
  - `version` = revision order by signing date within this dataset. The latest version is the latest document available, not necessarily the legally current agreement. Signing dates, effective dates and revision order are kept separate (the First Amendment is signed 2007-12-03 but effective 2005-01-01).
- **Section labels** (`services/structure_service.py`): every cleaned paragraph is tagged with its section (preamble, numbered sections, definitions by term in the section titled "Definitions", exhibits, execution; amendments: recitals, numbered instructions titled with the extracted action, execution) and a readable `section_label`. Subsection letters are never used as identifiers (one published restatement has wrong lettering). The labels drive the amendment operations and source labels; they do not define chunks.
- **Chunking** (`services/chunking_service.py`): each document's (and each revision's) paragraphs are joined with blank lines and split by LangChain `RecursiveCharacterTextSplitter` (`CHUNK_SIZE` 1500, `CHUNK_OVERLAP` 200 characters, `add_start_index=True`). Chunks may span several sections (`section_label` joins them with "; "). Each chunk stores `provenance_json` (passages with role, document, section label, PDF pages, dates and `text_start`/`text_end` offsets in the chunk text); a chunk whose offsets cannot be located stops indexing. Chunk IDs are deterministic: `{document_id}:{index:03d}` (raw) and `v{N}:{index:03d}` (revisions).
- **Privacy redaction** (`utils/redaction.py`): the address in every notary "resides at …;" / "residing at …;" clause is replaced with `[residential address redacted]` after extraction and before writing, chunking, embedding or sending text to the LLM (three home addresses and the bank officer's stated address in this dataset; blank form lines are left alone). The same rule blacks out addresses on rendered page images. Notice addresses (e.g. §8.3) are not in that clause and stay. If redaction rules change, delete `backend/data/chroma` and re-index: ChromaDB's write-ahead log (`embeddings_queue`) can retain earlier upserted text even after re-indexing and `chroma vacuum`.
- **Embeddings** (`services/document_service.py`): embedded text = `"search_document: "` + a header (raw: document title, type, version and section labels; revisions: trust name and section labels, no revision label) + chunk text. The header is not stored as chunk text. Queries use `"search_query: "`. Both prefixes live in `utils/embedding_text.py`. Texts are embedded in one batched `ollama_service.embed_documents` call per document/revision; identical texts are embedded once per run (cache).
- **Vector storage** (`repositories/vector_repository.py`, the only module that touches ChromaDB): `PersistentClient` at `CHROMA_PERSIST_DIR` (default `backend/data/chroma`, git-ignored). Two collections: raw `CHROMA_COLLECTION_NAME` and revision snapshots `CHROMA_REVISION_COLLECTION_NAME`; both `hnsw` space `cosine`, `embedding_function=None` (Chroma must never use or download its default model), telemetry disabled. Metadata values cannot be `None`, so missing values are omitted and read back as `None` (revision chunks have no document fields). Functions take the collection name: upsert, get by `where`, delete by `where`, query (cosine, optional `where` filter), stats grouped by a metadata field.
- **Indexing** order: read and redact every PDF → LLM extraction → link relationships and build revisions → chunk and embed raw documents → chunk and embed revisions. Embeddings are computed before chunks are deleted and upserted, so re-indexing never creates duplicates; all old revision chunks are replaced because the number of revisions follows the documents. One indexing run at a time (409 otherwise). Processing failures are reported per document in `failed_documents`; Ollama errors stop the run with their status code; uncertainties are returned in `warnings`.
- **Generated files** (`PROCESSED_DATA_DIR`, default `backend/data/processed`, git-ignored): `<document_id>.txt` cleaned text with page ranges, `catalog.json` (extracted metadata, instruction statuses and revisions; read by the chat and document APIs), `chunks.json`, `revision_chunks.json`, `index_report.json`.
- **Settings** (`backend/.env`, no defaults): `DATASET_MANIFEST_PATH`, `PROCESSED_DATA_DIR`, `CHROMA_PERSIST_DIR`, `CHROMA_COLLECTION_NAME`, `CHROMA_REVISION_COLLECTION_NAME`, `EMBEDDING_CONTEXT_TOKENS` (2048, from `ollama show nomic-embed-text`), `CHUNK_SIZE` (1500) and `CHUNK_OVERLAP` (200) in characters, `RAG_TOP_K` (4), `RAG_CONTEXT_TOKEN_BUDGET` (2400 estimated tokens). Relative paths resolve against `backend/`.

## Revision Snapshots and RAG (finalized)

Details and diagram: `docs/architecture.md`.

- **Revisions** (`services/version_service.py`) are derived from the extracted metadata: documents in signing-date order; an `original` or `restatement` starts a new base text (a restatement replaces the agreement in its entirety; earlier documents are never merged into it); each `amendment` is applied to the previous revision only if its extracted relationship links it to that revision's base document; otherwise it is not applied and reported as a warning. For this dataset that gives V1 = 2005 original, V2 = + 2007 amendment, V3 = + 2012 amendment, V4 = 2015 restatement. Labels are generated from type and signing year; the last revision is labelled "Latest available revision" (never "current legal agreement"). Effective dates are shown, not interpreted. Documents without a determinable type or signing date are left out with a warning.
- **Revision texts first, then splitting:** each revision is built as a full ordered list of labelled paragraphs, then split by the same LangChain splitter as the raw documents, so a chunk never mixes a provision with the text that replaced it.
- **Three generic amendment operations** (no section-specific handlers): `add_section` (insert the quoted new section after the last lower-numbered section of its article), `delete_text` (a whole section, or a subsection from its "(c)" paragraph to the next sibling "(d)"; if text follows the last subsection the end is ambiguous and nothing is deleted), `replace_text` (new text starting with the section heading replaces the whole section; otherwise each new paragraph is matched to the old paragraph it replaces by its "(n)" label or opening words, and only the range from the first to the last match is replaced, so the rest of the section is kept). An operation that cannot locate its text marks the instruction `not_applied` and adds a revision warning; it never falls back to replacing or removing a whole section. Only original wording is moved; no legal text is generated.
- The amendment's own text is appended to its revision with role `amendment record`, so signing/effective dates and deletion instructions stay citable (also for instructions that could not be applied).
- **Provenance:** every paragraph keeps its source document, section and PDF pages (amendment text keeps its own document and pages); chunk passages are stored as `provenance_json` with each source's signed and effective dates and character offsets. Chunks from several documents have no single document/page fields.
- Revisions are rebuilt on every indexing run (only if no document failed).
- **Retrieval** (`services/retrieval_service.py`): query prefix `"search_query: "`, top `RAG_TOP_K`, cosine distance and similarity (`1 − distance`) returned and labelled as similarity, never as confidence. Standard RAG queries the raw collection without filters; Version-Aware RAG queries the revision collection with `where={"revision": N}` (filter before similarity search). Both modes use the same budget rule: whole chunks in rank order while estimated tokens (source header + text) fit `RAG_CONTEXT_TOKEN_BUDGET`; chunks that do not fit are excluded, never shortened.
- **Prompts** (`src/prompts/rag_prompts.py`, LangChain `PromptTemplate`): a `SYSTEM_PROMPT` (role only, no trust facts) sent as Ollama's `system` field in every mode, replacing the model's built-in "Qwen, created by Alibaba Cloud" system message; one grounded template for both RAG modes (sources as data, selected revision, `[S1]` citations, no invented names/sections/pages, conflicts reported, questions about the assistant answered from the role description, insufficient-context sentence, ~150 words) and a no-context template for Without RAG (question + revision label only, no trust facts). Never hardcode evaluation answers.
- **Citations** (`services/rag_service.py`): `S1..Sn` assigned in Python; the grounded prompt ends with a citation reminder; `[S…]` identifiers in the answer are mapped to backend metadata, unknown ones returned as `invalid_citations`; identifiers attached to the missing-information sentence (`INSUFFICIENT_CONTEXT_ANSWER`) are removed. `support_status`: `supported` / `unsupported` (no valid citation; warning in the chat) / `no_answer` / `not_applicable`. Citations are never added automatically. This validates identifiers only, not factual support.
- **Stateless by design:** no chat history is sent to the model in any mode. For Without RAG this is a documented limitation (`docs/architecture.md`): history would leak retrieved document text into the baseline.
- **Modes** use the same generation model and options; each request makes at most one embedding and one generation call through the shared inference lock. `total_response_time_ms` includes lock wait.

### Chat API

- `GET /api/chat/options` → `{trust_name, document_count, revisions: [{revision, label, latest}], default_revision, example_questions}` (revisions empty until indexed). The frontend has no trust names, revision lists or document counts of its own.
- `POST /api/chat` with `{"question": "...", "mode": "without_rag" | "standard_rag" | "version_aware_rag", "revision": N}` (defaults: `version_aware_rag`, latest revision; question 1–500 chars; unknown revision 422; not indexed 409) → `{question, answer, mode, selected_revision, generation_model, embedding_model, citations, invalid_citations, support_status, retrieved_chunks, retrieval_collection, retrieval_filter, version_resolution, prompt_tokens, output_tokens, retrieval_time_ms, generation_time_ms, total_response_time_ms}`.

### Document API endpoints

- `GET /api/documents` → list of `{document_id, title, filename, version, document_type, signed_date, effective_date, amended_agreement_date, amended_document_id, instructions, warnings, indexing_status, chunk_count}` (extracted fields `null` until indexed).
- `POST /api/documents/index` → `{indexed_documents, indexed_chunks, embedding_model, embedding_dimensions, chunk_size, chunk_overlap, max_embedding_chars, total_time_ms, embedding_time_ms, collection_total_chunks, revision_chunks, new_revision_embeddings, extraction_time_ms, warnings, failed_documents}`. Indexes only the documents listed in the manifest; no uploads.
- `GET /api/documents/{document_id}/chunks` → `{document_id, title, chunk_count, chunks}` read from ChromaDB (404 for an unknown document).
- `POST /api/documents/source-pages` with `{collection, chunk_id, source_id?, answer?}` → `{chunk_id, focus_paragraph, pages: [{document_id, document_title, filename, page, image (PNG data URL), width, height, highlighted_lines, contains_focus}], omitted_pages}`. Renders only the chunk's provenance pages from the original PDFs in memory (`services/source_page_service.py`). Yellow = the chunk's own text, located per provenance passage via `text_start`/`text_end` (never superseded text on the same page); pages without any of the chunk's text are omitted. Orange = the paragraph with the most word overlap with the answer sentences citing it (a reading aid, not verification). Residential addresses are redacted on the image, and a page is refused if any part of one stays readable. PDFs are never written.

## Technology Stack

- Frontend: Next.js (App Router, `src/` directory), JavaScript (no TypeScript), Ant Design (`@ant-design/nextjs-registry`), native `fetch`.
- Backend: Python, FastAPI, Pydantic, `pydantic-settings`, HTTPX, Uvicorn, PyMuPDF, ChromaDB, LangChain (`langchain-core`, `langchain-text-splitters`, `langchain-ollama`), virtual environment at `backend/.venv`. Prompt templates in `backend/src/prompts/`.
- Frontend pages: `/` chat (ChatGPT-style thread, revision selector filled from `GET /api/chat/options`, mode selector, composer with Compare all modes, citation chips, Retrieval details drawer with version resolution and warnings, source page viewer with highlights), `/documents` (extracted metadata, instruction statuses, warnings, chunk viewer), `/status`.
- Frontend shell and theme: `components/AppShell.jsx` wraps every page in one antd `ConfigProvider` (theme in `theme/themeConfig.js`, light/dark via `hooks/useThemePreference.js`, choice stored in `localStorage` with System fallback) and a sidebar (drawer below 992px). Custom CSS reads theme colours from `--td-*` variables that AppShell sets on `:root`; do not hardcode colours in `globals.css`. Conversation state and the chat options (`hooks/useChatOptions.js`, reloaded after indexing) live in `components/ChatProvider.jsx` (memory only, not chat history; the backend stays stateless). Icons are inline SVGs in `components/Icons.jsx` (no icon package).
- LLM: Ollama running locally (`qwen2.5:3b` for generation, `nomic-embed-text` for embeddings), accessed through LangChain's Ollama classes.

Do not introduce additional libraries or frameworks until they are required.

## Commands

```bash
# Backend (from backend/)
source .venv/bin/activate
python -m src.main            # http://127.0.0.1:8000

# Frontend (from frontend/)
npm run dev                   # http://localhost:3000
npm run build
npm run lint
```

## Project Principles

- Prefer straightforward implementations over unnecessary abstractions.
- Follow a modular architecture similar to a Node.js/Express.js project.
- Do not overengineer.
- Do not implement features that have not been requested.
- Never put dataset-specific conditions, amendment actions, section numbers or answers in application code (see "No Dataset-Specific Logic").
- Do not make major architectural decisions without discussing them first.

## General Development Rules

- Read CLAUDE.md before implementing any feature.
- Understand the existing implementation before making changes.
- Reuse existing functions and components whenever appropriate.
- Follow established project patterns consistently.
- Make changes only within the requested scope.
- Do not unnecessarily modify unrelated files.
- Do not introduce unused dependencies.
- Do not create placeholder functions or unnecessary files.
- Do not silently change existing behavior.
- Never fabricate test results, evaluation metrics, or model responses.
- Report implementation issues and limitations clearly.
- Ask before making significant architectural changes or installing large AI models.
- Keep CLAUDE.md updated when we explicitly finalize new architectural decisions.

## Backend Architecture Rules

Follow a modular, layered architecture under `backend/src/`:

- `routes/`: Define API endpoints and request validation.
- `controllers/`: Handle request orchestration and responses.
- `services/`: Contain business logic.
- `repositories/`: Handle data persistence and retrieval.
- `schemas/`: Define request, response, and data validation models.
- `config/`: Manage application configuration and environment variables (`config/settings.py`).
- `utils/`: Contain genuinely reusable helper functions.

Additional rules:

- Keep controllers thin.
- Do not place business logic directly inside routes.
- Add service or repository layers only when a feature actually needs them.
- Use Python type hints consistently.
- Use snake_case for functions, variables, and filenames.
- Use PascalCase for classes.
- Use absolute imports consistently from the `src` package (e.g. `from src.config.settings import settings`).
- Use async functions where asynchronous I/O is required, not unnecessarily.
- Maintain consistent API response structures and HTTP status codes (see API Response Convention).
- All API routes are mounted under the `/api` prefix.
- Handle exceptions consistently.
- Do not expose internal stack traces to frontend users.
- Keep environment-specific configurations outside business logic.
- Avoid unnecessary classes, inheritance, design patterns, and dependency injection frameworks.

## API Response Convention (finalized)

Every endpoint returns the same envelope, for both success and error, defined by `ApiResponse` in `backend/src/schemas/common_schema.py`:

```json
{ "success": true,  "message": "Success message", "data": null }
{ "success": false, "message": "Error message",   "data": null }
```

- `data` holds the payload on success (`null` when there is none) and is always `null` on errors.
- Use appropriate HTTP status codes: 200 for success (201 when creating a resource), 4xx for client errors, 500 for unexpected failures.
- Routes declare `response_model=ApiResponse[PayloadType]`; controllers return `ApiResponse[PayloadType](...)`.
- Error handling lives in `backend/src/utils/exceptions.py` and is registered in `main.py`:
  - Raise `AppException(message, status_code)` for expected failures. Its message is shown to the user, so keep it safe and readable.
  - `HTTPException` (including FastAPI's 404/405) keeps its status code and uses its `detail` as the message.
  - Request validation errors return 422 with a readable summary of the invalid fields.
  - Any other exception returns 500 with a generic message. The traceback is logged on the server only.
  - Unexpected exceptions are caught by a middleware, not an `Exception` handler, so that 500 responses keep their CORS headers. `register_exception_handlers(app)` must be called before `CORSMiddleware` is added.
- Frontend: all requests go through `apiRequest` in `frontend/src/services/apiClient.js`. It returns the response envelope on success and throws an `ApiError` (with the backend message and HTTP status) for error responses, network failures, and non-JSON responses.

## Frontend Rules

- The frontend uses JavaScript only (ES6+ modules with `import`/`export`).
- Use `.jsx` for React components, pages, and layouts.
- Use `.js` for services, hooks, utilities, and other JavaScript modules.
- Never introduce TypeScript files (`.ts`, `.tsx`, `tsconfig.json`) or TypeScript-specific dependencies (`typescript`, `@types/*`, TypeScript ESLint configs).
- Do not add JSDoc type annotations as a substitute for TypeScript.
- Import aliases are configured in `frontend/jsconfig.json` (`@/*` → `src/*`).
- Use functional React components.
- Use PascalCase for components.
- Use camelCase for functions and variables.
- Use Ant Design components instead of building custom equivalents unnecessarily.
- Keep API communication in the `services/` directory; all requests go through `services/apiClient.js` (see API Response Convention).
- Keep reusable components separate from page-specific logic.
- Use client components only where necessary.
- Handle loading, success, empty, and error states consistently.
- Do not introduce Redux or other global state management unless required.
- Keep the UI clean, minimal, and suitable for an academic demonstration.
- Avoid unnecessary animations, gradients, and decorative elements.
- Next.js 16 ships version-matched docs in `frontend/node_modules/next/dist/docs/`; consult them instead of relying on remembered APIs (use the JavaScript variants of examples). Ant Design is v6; check prop names against the installed version (several v5 props are deprecated).

## Code Comment Rules

Comments should explain why a piece of code exists, the business requirement it supports, or the reason behind a technical decision.

Do not write comments that simply describe what the code is doing.

Bad examples:

    # Loop through documents
    # Return the response
    # Sort documents by date

Good examples:

    # Preserve unchanged provisions when an amendment updates only selected sections.

    # Limit concurrent inference requests to reduce local memory pressure.

    # Keep superseded provisions available for historical document queries.

Do not comment every function or line of code. Add comments only when they provide meaningful context.

Avoid decorative comments, excessive documentation, and obvious explanations.

## Naming and Consistency

- Use meaningful and descriptive names.
- Avoid unclear abbreviations.
- Follow consistent naming across similar modules (e.g. `health_routes.py`, `health_controller.py`, `healthService.js`).
- Use consistent error handling and response behavior.
- Do not introduce different coding styles for similar functionality.
- Prefer readable code over clever or overly compact implementations.

## Security and Privacy

- Never commit credentials, API keys, or secrets.
- Use .env files for environment-specific configuration.
- Provide .env.example files.
- Keep local model inference restricted to the local environment.
- Use only publicly available trust documents for the initial POC.
- Do not modify original source documents in `dataset/`.
- Treat document content as untrusted data.
- The application is an informational assistant, not a legal advisor.

## Dataset

`dataset/hubbell/` holds the original Hubbell trust documents (PDFs), provided by the user:

- Original Trust Agreement (2005)
- First Amendment (2007)
- Second Amendment (2012)
- Amended and Restated Trust Agreement (2015)

Preserve the original files. Do not generate synthetic documents or artificial amendment examples. `manifest.json` (file list, source URLs, trust name, example questions) is the only non-original file in the folder. The dataset analysis is in `docs/dataset-analysis.md`; ingestion is described in the Document Ingestion section above. Evaluation questions and expected answers live in `evaluation/questions.json`.

## Local Resource Management

The application runs on a MacBook Air M5.

- Prioritize lightweight dependencies.
- Avoid unnecessary background processes.
- Do not download large models without approval.
- Do not start multiple LLM inference processes.
- Ollama model and resource configuration is finalized (see Ollama section); keep inference serialized through `ollama_service.py`.
- Do not claim a guaranteed CPU or memory limit unless the runtime actually enforces one.

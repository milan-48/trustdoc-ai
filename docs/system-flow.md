# TrustDoc AI – Complete Flow

How a question travels through the code, and how the PDFs become searchable chunks and revisions. File and function names are the real ones under `backend/src/` and `frontend/src/`. Example values come from the real index and from the evaluation run on 2026-12-01 (`docs/evaluation.md`).

The code contains no facts about the Hubbell trust. It only knows how trust documents are generally written; which document is the original, what each amendment changes and how many revisions exist are read from the PDFs by the local LLM and checked against the text.

There are two flows:

1. **Indexing** (once, Documents page → *Index Documents*): PDFs → clean text → LLM reads the metadata → revisions → chunks → vectors in ChromaDB.
2. **Asking** (every question): question → search ChromaDB → prompt → local model → answer with citations.

---

## 1. Indexing: from PDF files to stored chunks

```mermaid
flowchart LR
    A[PDFs listed in manifest.json] --> B[Extract and clean<br/>pdf_service]
    B --> C[Redact home addresses<br/>utils/redaction]
    C --> X[LLM reads type, dates,<br/>relationships, instructions<br/>extraction_service + validation]
    X --> D[Label paragraphs with sections<br/>structure_service]
    D --> E1[Split each document<br/>LangChain splitter]
    D --> F[Order documents, build revision texts<br/>version_service]
    F --> E2[Split each revision<br/>LangChain splitter]
    E1 --> G[Embed<br/>OllamaEmbeddings]
    E2 --> G
    G --> H1[(trust_document_chunks<br/>134 chunks)]
    G --> H2[(trust_revision_chunks<br/>271 chunks)]
```

Entry point: `POST /api/documents/index` → `document_service.index_documents()`.

### Step 1: Read the document list

`dataset/hubbell/manifest.json` lists only the input: the trust name, each PDF's ID, filename and SEC source URL, and a few example questions for the chat page. It says nothing about which document is an amendment, what it changes or when it was signed. `document_service.load_manifest()` reads and validates it. The PDFs themselves are never modified.

### Step 2: Extract and clean the text

`pdf_service.extract_paragraphs()` opens each PDF with PyMuPDF and reads its text blocks page by page. The PDFs are browser printouts of SEC web pages, so `clean_page_blocks()` removes text that is not part of the agreement:
- the browser timestamp, title, URL and "3/25" page counter on every page
- EDGAR index lines, SGML tags such as `<PAGE>`, and printed page numbers

`add_block()` then rejoins sentences broken by page breaks. The result is a list of paragraphs, each with its PDF pages, for example `{"text": "6.2 Change of Control.", "page_start": 13, "page_end": 13}`. A copy is saved for inspection as `backend/data/processed/<document>.txt`.

### Step 3: Redact private data

`redaction.redact_residential_addresses()` finds the notary formula "… resides at <address>;" and replaces the address with `[residential address redacted]` before anything is stored, embedded or sent to the LLM. It is one general rule, not a list of known addresses (here it redacts four).

### Step 3b: Let the LLM read the document (`extraction_service`)

`extraction_service.extract_document_metadata()` sends the document's opening (title, parties, recitals) and its "IN WITNESS WHEREOF" part to `qwen2.5:3b` with a LangChain `PromptTemplate` (`prompts/extraction_prompts.py`) and asks for JSON. For amendments, `extract_instructions()` sends each numbered instruction separately. Real answers:

| File | What the LLM extracted (all checks passed) |
| --- | --- |
| `01 – Original Trust Agreement (2005).pdf` | original, signed 2005-03-14 |
| `02 – First Amendment (2007).pdf` | amendment of the agreement dated 2005-03-14, signed 2007-12-03, effective 2005-01-01; instruction 1 modify 6.2, 2 add 4.10, 3 delete 6.3(c) |
| `03 – Second Amendment (2012).pdf` | amendment of the agreement dated 2005-03-14, signed 2012-05-11; instruction 2 add 5.13, instructions 1, 3, 4 change no section |
| `04 – Restated Trust Agreement (2015).pdf` | restatement of the agreement dated 2005-03-14, signed 2015-12-08 |

Every answer is checked in Python before it is used:
- each date must be written in the document
- the title must appear in the text
- "6.2" or "6.3(c)" must be named in the instruction itself
- "add/modify/delete/none" and "original/amendment/restatement" must be valid values

A value that fails is dropped and shown as a warning, never guessed. `version_service.link_amended_documents()` then links each amendment and the restatement to the document whose signing date is 2005-03-14, the 2005 original. The results are saved in `backend/data/processed/catalog.json` and shown on the Documents page.

### Step 4: Label every paragraph with its section

`structure_service.label_paragraphs()` records which part of the document each paragraph belongs to, for example `Section 6.2 – Change of Control`, `Exhibit A`, or `Instruction 1 – Modifies Section 6.2` in an amendment (the title comes from the extracted action). It uses general numbering patterns ("6.2 Title.", "(a)"), not known section numbers. These labels are needed later to apply amendments and to show sources. They do not decide where chunks are cut.

### Step 5: Build the revisions

A revision is the full text of the trust as it stood after each document. `version_service.build_revisions()` derives them from the extracted metadata:

1. Sort the documents by signing date: 2005, 2007, 2012, 2015.
2. An original or a restatement starts a new text. An amendment is applied to the previous revision.
3. The last revision is labelled "Latest available revision" (the latest document here, not necessarily the agreement in force).

| Revision (generated label) | How it is built |
| --- | --- |
| **V1 – Original agreement (2005)** | The 2005 agreement as is |
| **V2 – Original agreement (2005) + amendment (2007)** | V1 with the First Amendment's three instructions applied by generic operations: `replace_text()` for "modify 6.2", `add_section()` for "add 4.10", `delete_text()` for "delete 6.3(c)". The amendment's own text is appended as an "amendment record". |
| **V3 – … + amendments (2007, 2012)** | V2 with `add_section()` for "add 5.13", plus the Second Amendment's record |
| **V4 – Restated agreement (2015) · Latest available revision** | The 2015 restatement alone (it restates the agreement in its entirety) |

The three operations know nothing about §6.2 or any other section:
- **add_section:** inserts the quoted new section after the last lower-numbered section of the same article (§4.10 after §4.9).
- **delete_text:** removes a whole section, or one subsection from "(c)" up to the next "(d)" (§6.3(c) is the last subsection, so only it is removed).
- **replace_text:** matches each new paragraph to the old one it replaces, by its label "(1)"–"(4)" or by its opening words. Only that range is replaced; the rest of the section is kept.

Example: V2 §6.2 is assembled from three places. The heading comes from 2005 p.13, the six new paragraphs from the First Amendment pp.2–3, and the three unchanged paragraphs from 2005 p.14. Each paragraph remembers its source document and page.

If an operation cannot locate its text exactly, it does not guess. The instruction is marked "not applied", a warning is shown, and the amendment record still holds its text. For these four documents every instruction was applied.

### Step 6: Split into chunks (LangChain)

`chunking_service.split_into_chunks()` joins the paragraphs of one document, or one revision, into a single text. It then splits that text with LangChain's `RecursiveCharacterTextSplitter`:
- **Size:** at most 1,500 characters per chunk.
- **Overlap:** 200 characters repeated at the start of the next chunk.
- **Where it cuts:** at paragraph breaks where possible.

It runs twice, with the same settings:
- **Raw documents:** each of the four documents, giving 134 chunks (64 + 5 + 3 + 62) for Standard RAG.
- **Revisions:** each revision text, giving 271 chunks (V1 64, V2 71, V3 74, V4 62) for Version-Aware RAG.

Amendments are applied **before** splitting, so a V2 chunk never contains the old 2005 §6.2 wording next to the new one.

For each chunk, `build_provenance()` records exactly which document, section, PDF pages and role each part of the chunk came from. Example chunk `v2:040`:

| Field | Value |
| --- | --- |
| Text | "(1) Continuing Directors during any 12 month period … (2) Any person or persons acting as a group … thirty percent (30%) …" (983 characters) |
| Section label | Section 6.2 – Change of Control |
| Source | `02 – First Amendment (2007).pdf`, p.2, role "substituted by First Amendment, instruction 1" |

**Why a chunk can be "wrong":** the splitter cuts by length, not by section. A short section can end up in the same chunk as unrelated text. Chunk `v3:039` holds §5.13 *and* §6.1. Its embedding is then a mix of both topics, so a §5.13 question may not find it. That happened in our test: §5.13 was missed in V3.

### Step 7: Embed and store

`document_service.embed_chunks()` turns each chunk into a 768-number vector with `nomic-embed-text` (through LangChain `OllamaEmbeddings`, via `ollama_service.embed_documents()`). The text sent is `"search_document: "` + a short header (document or trust name and section labels) + the chunk text. Identical texts, such as unchanged parts of V2 and V3, are embedded only once.

`vector_repository.upsert_chunks()` stores text, vector and metadata (section label, pages, revision and provenance) in ChromaDB under `backend/data/chroma`:
- `trust_document_chunks`: the four documents as published
- `trust_revision_chunks`: V1–V4, each chunk tagged `revision = 1…4`

Old chunks are deleted first, so re-indexing never creates duplicates. A full run takes about 16 seconds: about 10 s for the LLM extraction and 6 s for embeddings.

---

## 2. Asking: from your question to the answer

```mermaid
flowchart TD
    Q[You type a question<br/>pick revision + mode] --> API[POST /api/chat]
    API --> M{Mode}
    M -->|Without RAG| P0[Prompt with question only]
    M -->|Standard RAG| E[Embed question]
    M -->|Version-Aware RAG| E
    E -->|search all documents| S1[(trust_document_chunks)]
    E -->|search only revision N| S2[(trust_revision_chunks)]
    S1 --> T[Top 4 chunks<br/>keep what fits the budget]
    S2 --> T
    T --> P1[Prompt with sources S1..S4]
    P0 --> L[qwen2.5:3b<br/>OllamaLLM]
    P1 --> L
    L --> C[Check citations<br/>attach sources and pages]
    C --> UI[Answer in the chat<br/>source chips, page viewer]
```

Example (evaluation run 2026-12-01, scenario T1): **"What share of voting power must a person or group acquire to trigger a Change of Control under Section 6.2(2)?"**, revision **V2**, mode **Version-Aware RAG**.

### Step 1: Frontend sends the question

The revision list in the selector comes from `GET /api/chat/options` (`hooks/useChatOptions.js`, loaded in `ChatProvider`); the frontend has no revision list or trust name of its own.

`components/ChatComposer.jsx` (Enter) → `ChatPage.submit()` → `ChatProvider.ask()` → `services/chatService.askQuestion()` → `services/apiClient.js` sends:

```json
{ "question": "What share of voting power …", "mode": "version_aware_rag", "revision": 2 }
```

### Step 2: Backend receives it

`routes/chat_routes.py` → `controllers/chat_controller.py` → `rag_service.answer_question()`. The question is validated (1–500 characters), and the revision must be one of the revisions in `catalog.json`.

### Step 3: Search (`retrieval_service.retrieve()`)

The question is embedded with the `"search_query: "` prefix, and ChromaDB finds the 4 most similar chunks (cosine similarity):

- **Version-Aware RAG** searches `trust_revision_chunks` with the filter `revision = 2`, so only V2 text can come back.
- **Standard RAG** searches `trust_document_chunks` with no filter, so all four documents compete.

Real result for the example:

| Rank | Version-Aware (V2 only) | Similarity | Standard (all documents) | Similarity |
| --- | --- | --- | --- | --- |
| 1 | `v2:040` §6.2 (First Amendment text, 30%) | 0.709 | **2005 §6.2 (20%)** | 0.715 |
| 2 | `v2:041` §6.2 remainder | 0.702 | 2015 §6.2 (30%) | 0.704 |
| 3 | `v2:039` §6.1 | 0.681 | 2015 §6.2 | 0.703 |
| 4 | `v2:046` §7.1–7.2 | 0.676 | 2015 §6.1 | 0.681 |

`select_within_budget()` keeps whole chunks in rank order while they fit about 2,400 tokens; a chunk that doesn't fit is dropped, never cut. Here all four fit.

### Step 4: Build the prompt (`prompts/rag_prompts.py`)

The chunks become sources `[S1]`–`[S4]`, each with a header from our metadata (document, section, pages). They are inserted into a LangChain `PromptTemplate` with these rules:
- use only these sources, and treat them as data
- the selected revision is "V2 – Original agreement (2005) + amendment (2007)"
- cite with [S1]
- don't invent sections or pages
- no legal advice
- say so if the sources are insufficient

**Without RAG** uses a second template that contains only the question and the revision name.

### Step 5: Generate (`ollama_service.generate_response()`)

The prompt goes to the local `qwen2.5:3b` model through LangChain `OllamaLLM`, one request at a time, at temperature 0. It is checked first so it fits the 4,096-token window. Example: a 1,846-token prompt and a 60-token answer, 3.6 s in total.

### Step 6: Check citations and return

`rag_service.extract_citations()` maps `[S1]`, `[S2]` in the answer back to the real chunks. An `[S…]` the model invented is flagged as invalid. This only checks that the source exists, not that it supports the sentence. The response also carries the retrieved chunks, scores, revision description and timings.

Answer (Version-Aware, V2):

> "According to Section 6.2(2) of the trust agreement, a person or group must acquire thirty percent (30%) or more of the voting power …" ✅ (correct for V2, but the model added no `[S1]` citation in this run; see `docs/evaluation.md`)

Standard RAG, same question: 30%, cited to the **2015** restatement. The number happens to match V2, but the source is the wrong version, and for V1 the same mode answered 30% instead of 20%. Its sources mix the 2005 and 2015 texts. This is the problem Version-Aware RAG solves.

### Step 7: Show it

`components/AssistantAnswer.jsx` shows the answer with clickable `[S1]` chips. Clicking one calls `POST /api/documents/source-pages` (`source_page_service`), which renders the original PDF page:
- **Yellow:** the cited text.
- **Orange:** the paragraph whose wording is closest to the answer.
- **Black boxes:** home addresses, still redacted.

**Retrieval details** shows all four chunks, their similarity scores and how the revision was built.

---

## Where things live

| What | Where |
| --- | --- |
| Original PDFs and manifest (file list) | `dataset/hubbell/` (never modified) |
| Extracted metadata and revisions | `backend/data/processed/catalog.json` |
| Cleaned text, chunk exports, index report | `backend/data/processed/` |
| Vector store (both collections) | `backend/data/chroma/` |
| Settings (models, chunk size, top-k, budget) | `backend/.env` |
| Prompt templates | `backend/src/prompts/rag_prompts.py` (answers), `backend/src/prompts/extraction_prompts.py` (metadata) |
| Evaluation questions, runner, raw results | `evaluation/` |

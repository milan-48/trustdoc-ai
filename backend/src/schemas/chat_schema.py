from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

# 500 characters keeps the question inside the prompt reserve: OLLAMA_NUM_CTX (4096) must hold
# the instructions, the question, RAG_CONTEXT_TOKEN_BUDGET of sources and OLLAMA_NUM_PREDICT.
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
ChatMode = Literal["without_rag", "standard_rag", "version_aware_rag"]


class ChatRequest(BaseModel):
    question: Question
    mode: ChatMode = "version_aware_rag"
    # Revisions are derived from the documents at indexing time, so their number is not fixed
    # here; None selects the latest available revision. Unknown numbers are rejected by the service.
    revision: int | None = Field(default=None, ge=1)


class SourcePassage(BaseModel):
    role: str
    document_id: str
    document_title: str
    filename: str
    document_type: str
    section_label: str
    page_start: int
    page_end: int
    signed_date: str | None
    effective_date: str | None
    # Offsets of this passage within the chunk text.
    text_start: int
    text_end: int


class RetrievedChunk(BaseModel):
    rank: int
    # Assigned only to chunks included in the prompt (S1, S2, ...).
    source_id: str | None
    chunk_id: str
    section_label: str
    revision: int | None
    revision_label: str | None
    document_id: str | None
    document_title: str | None
    page_start: int | None
    page_end: int | None
    # Chroma cosine distance (0 = same direction) and similarity = 1 - distance.
    # These are similarity scores, not confidence or probability of correctness.
    cosine_distance: float
    cosine_similarity: float
    estimated_tokens: int
    included_in_prompt: bool
    excluded_reason: str | None
    provenance: list[SourcePassage]
    text: str


class Citation(BaseModel):
    source_id: str
    chunk_id: str
    section_label: str
    revision_label: str | None
    provenance: list[SourcePassage]


class SelectedRevision(BaseModel):
    revision: int
    label: str


class RevisionOption(BaseModel):
    revision: int
    label: str
    latest: bool


class ChatOptionsData(BaseModel):
    """What the chat page may offer, derived from the dataset and the last indexing run."""

    trust_name: str
    document_count: int
    # Empty until the documents have been indexed.
    revisions: list[RevisionOption]
    default_revision: int | None
    example_questions: list[str]


class ChatData(BaseModel):
    question: str
    answer: str
    mode: ChatMode
    selected_revision: SelectedRevision
    generation_model: str
    embedding_model: str | None
    # Citations whose identifiers match a supplied source. This checks identifiers only;
    # it does not prove that the cited source supports the statement.
    citations: list[Citation]
    invalid_citations: list[str]
    # "unsupported": a RAG answer that cites no supplied source, shown with a warning.
    support_status: Literal["supported", "unsupported", "no_answer", "not_applicable"]
    retrieved_chunks: list[RetrievedChunk]
    retrieval_collection: str | None
    retrieval_filter: dict | None
    version_resolution: dict | None
    prompt_tokens: int | None
    output_tokens: int | None
    retrieval_time_ms: int | None
    generation_time_ms: int
    total_response_time_ms: int

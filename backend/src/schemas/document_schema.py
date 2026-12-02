from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

IsoDate = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]


class ManifestDocument(BaseModel):
    document_id: str
    filename: str
    source_url: str


class DocumentManifest(BaseModel):
    """Input list of the dataset: which files belong to the trust. No extracted facts."""

    trust_id: str
    trust_name: str
    notes: list[str] = []
    documents: list[ManifestDocument]
    example_questions: list[str] = []


class AmendmentInstruction(BaseModel):
    instruction: int
    # Extracted by the LLM and checked against the instruction text; None when the model's
    # answer could not be verified.
    action: Literal["add", "modify", "delete", "none"] | None
    target_section: str | None
    description: str
    # Set when the revisions are built: applied, no_change (the instruction changes no section)
    # or not_applied (reported as a warning instead of guessing).
    status: Literal["pending", "applied", "no_change", "not_applied"] = "pending"
    note: str | None = None
    page_start: int
    page_end: int


class CatalogDocument(BaseModel):
    """A document as understood by the indexing run: manifest entry + extracted metadata."""

    document_id: str
    filename: str
    source_url: str
    title: str
    document_type: Literal["original", "amendment", "restatement"] | None
    # Revision order within this dataset (by signing date); not legal enforceability.
    version: int | None
    signed_date: IsoDate | None
    effective_date: IsoDate | None
    # Date of the existing agreement that an amendment or restatement says it changes, and the
    # document in the collection with that signing date (None if it is not in the collection).
    amended_agreement_date: IsoDate | None
    amended_document_id: str | None = None
    instructions: list[AmendmentInstruction] = []
    warnings: list[str] = []


class RevisionInfo(BaseModel):
    revision: int
    label: str
    latest: bool
    base_document_id: str
    amendment_document_ids: list[str]
    warnings: list[str]


class Catalog(BaseModel):
    trust_id: str
    trust_name: str
    documents: list[CatalogDocument]
    revisions: list[RevisionInfo]


class DocumentSummary(BaseModel):
    document_id: str
    title: str
    filename: str
    # Extracted values are None until the documents have been indexed.
    version: int | None
    document_type: str | None
    signed_date: str | None
    effective_date: str | None
    amended_agreement_date: str | None
    amended_document_id: str | None
    instructions: list[AmendmentInstruction]
    warnings: list[str]
    indexing_status: Literal["indexed", "not_indexed"]
    chunk_count: int


class DocumentChunk(BaseModel):
    chunk_id: str
    chunk_index: int
    document_id: str
    trust_id: str
    document_title: str
    document_version: int | None
    document_type: str | None
    filename: str
    # Sections the chunk overlaps, e.g. "Section 6.1 – ...; Section 6.2 – Change of Control".
    section_label: str
    text: str
    page_start: int
    page_end: int
    signed_date: str | None
    effective_date: str | None


class DocumentChunksData(BaseModel):
    document_id: str
    title: str
    chunk_count: int
    chunks: list[DocumentChunk]


class FailedDocument(BaseModel):
    document_id: str
    filename: str
    error: str


class IndexResultData(BaseModel):
    indexed_documents: int
    indexed_chunks: int
    embedding_model: str
    embedding_dimensions: int | None
    chunk_size: int
    chunk_overlap: int
    # Longest text sent to the embedding model (prefix + header + chunk), in characters.
    max_embedding_chars: int | None
    total_time_ms: int
    embedding_time_ms: int
    collection_total_chunks: int
    # Chunks per revision snapshot (empty if snapshots were not rebuilt because a document failed).
    revision_chunks: dict[int, int]
    new_revision_embeddings: int
    extraction_time_ms: int
    # Uncertainties found while extracting metadata or building revisions, reported not guessed.
    warnings: list[str]
    failed_documents: list[FailedDocument]


class SourcePagesRequest(BaseModel):
    # The collection and chunk come from a chat response (retrieval_collection, citation chunk_id).
    collection: str = Field(min_length=1, max_length=100)
    chunk_id: str = Field(min_length=1, max_length=200)
    source_id: str | None = Field(default=None, pattern=r"^S\d+$")
    answer: str = Field(default="", max_length=5000)


class SourcePage(BaseModel):
    document_id: str
    document_title: str
    filename: str
    page: int
    image: str
    width: int
    height: int
    highlighted_lines: int
    contains_focus: bool


class SourcePagesData(BaseModel):
    chunk_id: str
    focus_paragraph: str | None
    pages: list[SourcePage]
    omitted_pages: int

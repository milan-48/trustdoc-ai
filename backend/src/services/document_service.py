import asyncio
import json
import logging
import time
from pathlib import Path

from fastapi import status
from pydantic import ValidationError

from src.config.settings import resolve_path, settings
from src.repositories import vector_repository
from src.schemas.chat_schema import ChatOptionsData, RevisionOption
from src.schemas.document_schema import (
    AmendmentInstruction,
    Catalog,
    CatalogDocument,
    DocumentChunk,
    DocumentChunksData,
    DocumentManifest,
    DocumentSummary,
    FailedDocument,
    IndexResultData,
    ManifestDocument,
)
from src.services import (
    chunking_service,
    extraction_service,
    ollama_service,
    pdf_service,
    structure_service,
    version_service,
)
from src.utils.embedding_text import DOCUMENT_EMBEDDING_PREFIX
from src.utils.exceptions import AppException
from src.utils.redaction import redact_residential_addresses

logger = logging.getLogger(__name__)

# One indexing run at a time: concurrent runs would delete and rewrite the same chunks.
indexing_lock = asyncio.Lock()

# Extracted metadata and revisions of the last indexing run, read by the chat and document APIs.
CATALOG_FILENAME = "catalog.json"


def load_manifest() -> DocumentManifest:
    path = resolve_path(settings.dataset_manifest_path)
    try:
        return DocumentManifest.model_validate_json(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise AppException("Document manifest not found", status.HTTP_500_INTERNAL_SERVER_ERROR)
    except ValidationError:
        logger.exception("Invalid document manifest at %s", path)
        raise AppException("Document manifest is invalid", status.HTTP_500_INTERNAL_SERVER_ERROR)


def catalog_path() -> Path:
    return resolve_path(settings.processed_data_dir) / CATALOG_FILENAME


def load_catalog() -> Catalog | None:
    """The catalog of the last indexing run, or None if the documents were never indexed."""
    try:
        return Catalog.model_validate_json(catalog_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except ValidationError:
        logger.exception("Invalid catalog at %s", catalog_path())
        raise AppException(
            "Indexed metadata is invalid; index the documents again",
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


def require_catalog() -> Catalog:
    catalog = load_catalog()
    if catalog is None or not catalog.revisions:
        raise AppException(
            "No document revisions are available yet. Index the documents first.",
            status.HTTP_409_CONFLICT,
        )
    return catalog


def find_manifest_document(manifest: DocumentManifest, document_id: str) -> ManifestDocument:
    for document in manifest.documents:
        if document.document_id == document_id:
            return document
    raise AppException(f"Document '{document_id}' not found", status.HTTP_404_NOT_FOUND)


def get_pdf_path(document: ManifestDocument | CatalogDocument) -> Path:
    return resolve_path(settings.dataset_manifest_path).parent / document.filename


def read_document(document: ManifestDocument) -> list[dict]:
    """Extract, clean and redact one PDF, and write the cleaned text for inspection."""
    paragraphs = pdf_service.extract_paragraphs(get_pdf_path(document))
    # Redact before anything is written, chunked, embedded or sent to the LLM.
    redact_residential_addresses(paragraphs)

    processed_dir = resolve_path(settings.processed_data_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)
    (processed_dir / f"{document.document_id}.txt").write_text(
        pdf_service.format_cleaned_text(paragraphs), encoding="utf-8"
    )
    return paragraphs


async def understand_document(document: ManifestDocument, paragraphs: list[dict]) -> CatalogDocument:
    """Metadata and amendment instructions read from the document by the local LLM."""
    metadata = await extraction_service.extract_document_metadata(document.filename, paragraphs)
    instructions = []
    if metadata["document_type"] == "amendment":
        instructions = await extraction_service.extract_instructions(paragraphs)
    return CatalogDocument(
        document_id=document.document_id,
        filename=document.filename,
        source_url=document.source_url,
        version=None,
        instructions=[AmendmentInstruction(**instruction) for instruction in instructions],
        **metadata,
    )


def raw_embedding_header(chunk: dict) -> str:
    return (
        f"{chunk['document_title']} ({chunk['document_type']}, version {chunk['document_version']})\n"
        f"{chunk['section_label']}\n\n"
    )


def revision_embedding_header(trust_name: str, chunk: dict) -> str:
    # No revision label: revisions are separated by metadata filtering, so identical text in
    # two revisions produces the same embedding text and is embedded only once.
    return f"{trust_name}\n{chunk['section_label']}\n\n"


async def embed_chunks(chunks: list[dict], headers: list[str], cache: dict) -> tuple[list, int]:
    """Embed chunk texts, reusing vectors already computed for identical text.

    Returns the embeddings and how many texts had to be sent to Ollama.
    """
    texts = [DOCUMENT_EMBEDDING_PREFIX + header + chunk["text"] for chunk, header in zip(chunks, headers)]
    missing = list(dict.fromkeys(text for text in texts if text not in cache))
    for text, vector in zip(missing, await ollama_service.embed_documents(missing)):
        cache[text] = vector
    return [cache[text] for text in texts], len(missing)


def chunk_metadata(document: CatalogDocument, trust_id: str) -> dict:
    return {
        "document_id": document.document_id,
        "trust_id": trust_id,
        "document_title": document.title,
        "document_version": document.version,
        "document_type": document.document_type,
        "filename": document.filename,
        "signed_date": document.signed_date,
        "effective_date": document.effective_date,
    }


async def index_revisions(
    catalog: Catalog, revision_texts: dict[int, list[dict]], cache: dict
) -> tuple[dict, int]:
    """Split the revision texts with LangChain and replace all revision chunks in Chroma."""
    documents_by_id = {document.document_id: document for document in catalog.documents}
    revision_chunks = []
    for revision in catalog.revisions:
        revision_chunks.append(
            chunking_service.split_into_chunks(
                revision_texts[revision.revision],
                f"v{revision.revision}",
                documents_by_id,
                {
                    "trust_id": catalog.trust_id,
                    "revision": revision.revision,
                    "revision_label": revision.label,
                },
            )
        )

    embedded_per_revision = []
    newly_embedded = 0
    for chunks in revision_chunks:
        headers = [revision_embedding_header(catalog.trust_name, chunk) for chunk in chunks]
        embeddings, embedded = await embed_chunks(chunks, headers, cache)
        embedded_per_revision.append(embeddings)
        newly_embedded += embedded

    # All embeddings exist before anything is deleted. Every old revision is removed, because the
    # number of revisions follows the documents and may have changed since the last run.
    collection = settings.chroma_revision_collection_name
    vector_repository.delete_chunks(collection, {"revision": {"$gte": 1}})
    for chunks, embeddings in zip(revision_chunks, embedded_per_revision):
        vector_repository.upsert_chunks(collection, chunks, embeddings)

    all_chunks = [chunk for chunks in revision_chunks for chunk in chunks]
    write_json(resolve_path(settings.processed_data_dir) / "revision_chunks.json", all_chunks)
    return {revision.revision: len(chunks) for revision, chunks in zip(catalog.revisions, revision_chunks)}, newly_embedded


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def collect_warnings(catalog: Catalog, collection_warnings: list[str]) -> list[str]:
    warnings = list(collection_warnings)
    for document in catalog.documents:
        warnings.extend(f"{document.filename}: {warning}" for warning in document.warnings)
    for revision in catalog.revisions:
        warnings.extend(f"V{revision.revision}: {warning}" for warning in revision.warnings)
    return warnings


async def index_documents() -> IndexResultData:
    if indexing_lock.locked():
        raise AppException("Indexing is already in progress", status.HTTP_409_CONFLICT)

    async with indexing_lock:
        manifest = load_manifest()
        start = time.perf_counter()
        extraction_seconds = 0.0
        embedding_seconds = 0.0
        documents: list[CatalogDocument] = []
        paragraphs_by_document: dict = {}
        failed: list[FailedDocument] = []

        # 1. Read every PDF and let the LLM extract its metadata and amendment instructions.
        for document in manifest.documents:
            try:
                paragraphs = read_document(document)
            except (pdf_service.PdfExtractionError, ValueError, OSError) as error:
                # A document that cannot be processed is reported, not skipped silently.
                logger.exception("Processing failed for %s", document.filename)
                failed.append(
                    FailedDocument(
                        document_id=document.document_id, filename=document.filename, error=str(error)
                    )
                )
                continue
            # Ollama errors (unreachable, timeout, model missing) stop the whole run with their
            # own status code, since every remaining document would fail the same way.
            extraction_start = time.perf_counter()
            catalog_document = await understand_document(document, paragraphs)
            extraction_seconds += time.perf_counter() - extraction_start
            documents.append(catalog_document)
            paragraphs_by_document[document.document_id] = structure_service.label_paragraphs(
                {
                    "document_id": document.document_id,
                    "document_type": catalog_document.document_type,
                    "instructions": [i.model_dump() for i in catalog_document.instructions],
                },
                paragraphs,
            )

        # 2. Relationships and revision order come from the extracted metadata. Revisions need
        # every document; with a failed document they would be incomplete.
        collection_warnings = version_service.link_amended_documents(documents)
        revisions, revision_texts = [], {}
        if not failed:
            revisions, revision_texts, order_warnings = version_service.build_revisions(
                documents, paragraphs_by_document
            )
            collection_warnings += order_warnings
        catalog = Catalog(
            trust_id=manifest.trust_id,
            trust_name=manifest.trust_name,
            documents=documents,
            revisions=revisions,
        )

        # 3. Raw documents: split with LangChain, embed, replace in Chroma.
        cache: dict = {}
        indexed_chunks: list[dict] = []
        documents_by_id = {document.document_id: document for document in documents}
        collection = settings.chroma_collection_name
        for document in documents:
            chunks = chunking_service.split_into_chunks(
                paragraphs_by_document[document.document_id],
                document.document_id,
                documents_by_id,
                chunk_metadata(document, manifest.trust_id),
            )
            embedding_start = time.perf_counter()
            embeddings, _ = await embed_chunks(
                chunks, [raw_embedding_header(chunk) for chunk in chunks], cache
            )
            embedding_seconds += time.perf_counter() - embedding_start
            # Embeddings are computed before deleting, so a failure never leaves a document
            # half indexed. Deleting first removes chunks that new settings no longer produce.
            vector_repository.delete_chunks(collection, {"document_id": document.document_id})
            vector_repository.upsert_chunks(collection, chunks, embeddings)
            indexed_chunks.extend(chunks)

        # 4. Revision snapshots.
        revision_counts: dict = {}
        new_revision_embeddings = 0
        if revisions:
            revision_start = time.perf_counter()
            revision_counts, new_revision_embeddings = await index_revisions(catalog, revision_texts, cache)
            embedding_seconds += time.perf_counter() - revision_start

        dimensions = sorted({len(vector) for vector in cache.values()})
        if len(dimensions) > 1:
            raise AppException(
                f"Inconsistent embedding dimensions: {dimensions}", status.HTTP_502_BAD_GATEWAY
            )

        result = IndexResultData(
            indexed_documents=len({chunk["document_id"] for chunk in indexed_chunks}),
            indexed_chunks=len(indexed_chunks),
            embedding_model=settings.ollama_embedding_model,
            embedding_dimensions=dimensions[0] if dimensions else None,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            max_embedding_chars=max((len(text) for text in cache), default=None),
            total_time_ms=round((time.perf_counter() - start) * 1000),
            embedding_time_ms=round(embedding_seconds * 1000),
            collection_total_chunks=vector_repository.get_collection_stats(
                settings.chroma_collection_name, "document_id"
            )["total_chunks"],
            revision_chunks=revision_counts,
            new_revision_embeddings=new_revision_embeddings,
            extraction_time_ms=round(extraction_seconds * 1000),
            warnings=collect_warnings(catalog, collection_warnings),
            failed_documents=failed,
        )

        processed_dir = resolve_path(settings.processed_data_dir)
        write_json(processed_dir / "chunks.json", indexed_chunks)
        write_json(catalog_path(), catalog.model_dump())
        write_json(processed_dir / "index_report.json", result.model_dump())
        return result


def list_documents() -> list[DocumentSummary]:
    manifest = load_manifest()
    catalog = load_catalog()
    extracted = {document.document_id: document for document in catalog.documents} if catalog else {}
    chunk_counts = vector_repository.get_collection_stats(
        settings.chroma_collection_name, "document_id"
    )["counts"]

    summaries = []
    for document in manifest.documents:
        info = extracted.get(document.document_id)
        summaries.append(
            DocumentSummary(
                document_id=document.document_id,
                title=info.title if info else document.filename,
                filename=document.filename,
                version=info.version if info else None,
                document_type=info.document_type if info else None,
                signed_date=info.signed_date if info else None,
                effective_date=info.effective_date if info else None,
                amended_agreement_date=info.amended_agreement_date if info else None,
                amended_document_id=info.amended_document_id if info else None,
                instructions=info.instructions if info else [],
                warnings=info.warnings if info else [],
                indexing_status="indexed" if chunk_counts.get(document.document_id) else "not_indexed",
                chunk_count=chunk_counts.get(document.document_id, 0),
            )
        )
    # Revision order once known; documents that could not be placed come last.
    return sorted(summaries, key=lambda summary: summary.version or len(summaries) + 1)


def get_document_chunks(document_id: str) -> DocumentChunksData:
    document = find_manifest_document(load_manifest(), document_id)
    catalog = load_catalog()
    titles = {item.document_id: item.title for item in catalog.documents} if catalog else {}
    chunks = [
        DocumentChunk(**chunk)
        for chunk in vector_repository.get_chunks(
            settings.chroma_collection_name, {"document_id": document_id}
        )
    ]
    return DocumentChunksData(
        document_id=document.document_id,
        title=titles.get(document_id, document.filename),
        chunk_count=len(chunks),
        chunks=chunks,
    )


def get_chat_options() -> ChatOptionsData:
    manifest = load_manifest()
    catalog = load_catalog()
    revisions = catalog.revisions if catalog else []
    return ChatOptionsData(
        trust_name=manifest.trust_name,
        document_count=len(manifest.documents),
        revisions=[
            RevisionOption(revision=item.revision, label=item.label, latest=item.latest)
            for item in revisions
        ],
        default_revision=revisions[-1].revision if revisions else None,
        example_questions=manifest.example_questions,
    )

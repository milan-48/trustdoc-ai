import json

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config.settings import settings

PARAGRAPH_SEPARATOR = "\n\n"


def join_paragraphs(paragraphs: list[dict]) -> tuple[str, list[tuple[int, int]]]:
    """Full text of a document or revision, plus the character span of every paragraph."""
    spans = []
    offset = 0
    for index, paragraph in enumerate(paragraphs):
        if index:
            offset += len(PARAGRAPH_SEPARATOR)
        spans.append((offset, offset + len(paragraph["text"])))
        offset += len(paragraph["text"])
    return PARAGRAPH_SEPARATOR.join(paragraph["text"] for paragraph in paragraphs), spans


def build_provenance(
    chunk_start: int, chunk_end: int, paragraphs: list[dict], spans: list, documents_by_id: dict
) -> list[dict]:
    """Where each part of a chunk comes from: document, section, PDF pages and role.

    `text_start`/`text_end` are offsets into the chunk text, so every passage can be located
    again (e.g. to highlight it on the original PDF page).
    """
    passages: list[dict] = []
    for paragraph, (start, end) in zip(paragraphs, spans):
        overlap_start, overlap_end = max(start, chunk_start), min(end, chunk_end)
        if overlap_start >= overlap_end:
            continue
        last = passages[-1] if passages else None
        if (
            last
            and last["document_id"] == paragraph["document_id"]
            and last["role"] == paragraph["role"]
            and last["section_label"] == paragraph["section_label"]
        ):
            last["page_start"] = min(last["page_start"], paragraph["page_start"])
            last["page_end"] = max(last["page_end"], paragraph["page_end"])
            last["text_end"] = overlap_end - chunk_start
            continue
        document = documents_by_id[paragraph["document_id"]]
        passages.append(
            {
                "role": paragraph["role"],
                "document_id": document.document_id,
                "document_title": document.title,
                "filename": document.filename,
                "document_type": document.document_type,
                "section_label": paragraph["section_label"],
                "page_start": paragraph["page_start"],
                "page_end": paragraph["page_end"],
                "signed_date": document.signed_date,
                "effective_date": document.effective_date,
                "text_start": overlap_start - chunk_start,
                "text_end": overlap_end - chunk_start,
            }
        )
    return passages


def split_into_chunks(
    paragraphs: list[dict], id_prefix: str, documents_by_id: dict, metadata: dict
) -> list[dict]:
    """Split a full document or revision text with LangChain's RecursiveCharacterTextSplitter."""
    text, spans = join_paragraphs(paragraphs)
    # Paragraph breaks are the first separator tried, so chunks end at paragraph boundaries
    # whenever the size allows; CHUNK_OVERLAP repeats the end of a chunk at the start of the next.
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        add_start_index=True,
    )

    chunks = []
    for index, document in enumerate(splitter.create_documents([text])):
        start = document.metadata["start_index"]
        end = start + len(document.page_content)
        # Provenance relies on the offsets, so a mismatch must stop indexing.
        if text[start:end] != document.page_content:
            raise ValueError(f"Chunk {id_prefix}:{index} could not be located in the source text")

        provenance = build_provenance(start, end, paragraphs, spans, documents_by_id)
        labels = list(dict.fromkeys(passage["section_label"] for passage in provenance))
        single_document = len({passage["document_id"] for passage in provenance}) == 1
        chunks.append(
            {
                **metadata,
                # Deterministic: the same dataset and settings always give the same IDs, so
                # re-indexing overwrites chunks instead of adding duplicates.
                "chunk_id": f"{id_prefix}:{index:03d}",
                "chunk_index": index,
                "text": document.page_content,
                "section_label": "; ".join(labels),
                # Pages are only meaningful for a chunk from one document; otherwise the
                # provenance lists the pages of every contributing document.
                "page_start": min(p["page_start"] for p in provenance) if single_document else None,
                "page_end": max(p["page_end"] for p in provenance) if single_document else None,
                "provenance": provenance,
                "provenance_json": json.dumps(provenance, ensure_ascii=False),
            }
        )
    return chunks

from functools import lru_cache

import chromadb
from chromadb.config import Settings as ChromaSettings

from src.config.settings import resolve_path, settings

# Chunk fields stored as Chroma metadata. Text and embeddings are stored separately.
# Document fields are empty for revision chunks, whose provenance lists every source instead;
# revision fields are only present in the revision snapshot collection.
METADATA_FIELDS = (
    "chunk_index",
    "document_id",
    "trust_id",
    "document_title",
    "document_version",
    "document_type",
    "filename",
    "section_label",
    "page_start",
    "page_end",
    "signed_date",
    "effective_date",
    "revision",
    "revision_label",
    "provenance_json",
)


@lru_cache
def get_client() -> chromadb.ClientAPI:
    return chromadb.PersistentClient(
        path=str(resolve_path(settings.chroma_persist_dir)),
        # Keep everything local: no usage telemetry is sent from this POC.
        settings=ChromaSettings(anonymized_telemetry=False),
    )


@lru_cache
def get_collection(collection_name: str) -> chromadb.Collection:
    return get_client().get_or_create_collection(
        name=collection_name,
        configuration={"hnsw": {"space": "cosine"}},
        # Embeddings always come from nomic-embed-text via Ollama. Without this, Chroma would
        # fall back to its own default model and download it on first use.
        embedding_function=None,
    )


def to_metadata(chunk: dict) -> dict:
    # Chroma metadata values cannot be None, so unknown values (e.g. a missing effective date)
    # are omitted and read back as None.
    return {field: chunk[field] for field in METADATA_FIELDS if chunk.get(field) is not None}


def from_record(chunk_id: str, text: str, metadata: dict) -> dict:
    return {
        "chunk_id": chunk_id,
        "text": text,
        **{field: metadata.get(field) for field in METADATA_FIELDS},
    }


def upsert_chunks(collection_name: str, chunks: list[dict], embeddings: list[list[float]]) -> None:
    get_collection(collection_name).upsert(
        ids=[chunk["chunk_id"] for chunk in chunks],
        documents=[chunk["text"] for chunk in chunks],
        embeddings=embeddings,
        metadatas=[to_metadata(chunk) for chunk in chunks],
    )


def get_chunks(collection_name: str, where: dict) -> list[dict]:
    result = get_collection(collection_name).get(where=where, include=["documents", "metadatas"])
    chunks = [
        from_record(chunk_id, text, metadata)
        for chunk_id, text, metadata in zip(
            result["ids"], result["documents"], result["metadatas"]
        )
    ]
    return sorted(chunks, key=lambda chunk: chunk["chunk_index"])


def get_chunk(collection_name: str, chunk_id: str) -> dict | None:
    result = get_collection(collection_name).get(ids=[chunk_id], include=["documents", "metadatas"])
    if not result["ids"]:
        return None
    return from_record(result["ids"][0], result["documents"][0], result["metadatas"][0])


def delete_chunks(collection_name: str, where: dict) -> None:
    get_collection(collection_name).delete(where=where)


def query_chunks(
    collection_name: str, embedding: list[float], top_k: int, where: dict | None = None
) -> list[dict]:
    """Nearest chunks by cosine distance. `where` is applied by Chroma as a metadata filter, so
    only matching chunks are candidates for the similarity search."""
    result = get_collection(collection_name).query(
        query_embeddings=[embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    return [
        {**from_record(chunk_id, text, metadata), "cosine_distance": distance}
        for chunk_id, text, metadata, distance in zip(
            result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]
        )
    ]


def get_collection_stats(collection_name: str, group_by: str) -> dict:
    collection = get_collection(collection_name)
    metadatas = collection.get(include=["metadatas"])["metadatas"]
    counts: dict = {}
    for metadata in metadatas:
        key = metadata[group_by]
        counts[key] = counts.get(key, 0) + 1

    return {
        "collection_name": collection.name,
        "distance_metric": collection.configuration.get("hnsw", {}).get("space"),
        "total_chunks": collection.count(),
        "counts": counts,
    }

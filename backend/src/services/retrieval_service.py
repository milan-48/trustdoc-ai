import json
import time

from src.config.settings import settings
from src.prompts import rag_prompts
from src.repositories import vector_repository
from src.services import ollama_service
from src.utils.embedding_text import QUERY_EMBEDDING_PREFIX, estimate_tokens


async def retrieve(question: str, collection_name: str, where: dict | None = None) -> dict:
    """Embed the question and return the top-k chunks by cosine distance.

    Chroma applies `where` as a metadata filter, so for Version-Aware RAG only chunks of the
    selected revision are candidates for the similarity search.
    """
    start = time.perf_counter()
    query = await ollama_service.generate_embedding(QUERY_EMBEDDING_PREFIX + question)
    results = vector_repository.query_chunks(
        collection_name, query.embedding, settings.rag_top_k, where
    )

    chunks = []
    for rank, chunk in enumerate(results, start=1):
        chunk = {
            **chunk,
            "rank": rank,
            # Chroma's cosine space returns distance = 1 - cosine similarity.
            "cosine_similarity": 1 - chunk["cosine_distance"],
            "provenance": json.loads(chunk["provenance_json"]),
        }
        # The source header goes into the prompt with the text. Chunks spanning several
        # sections have long headers, so the budget must count them to keep the prompt in size.
        chunk["estimated_tokens"] = estimate_tokens(
            rag_prompts.format_source_header(chunk) + chunk["text"]
        )
        chunks.append(chunk)

    return {
        "chunks": chunks,
        "collection": collection_name,
        "filter": where,
        "retrieval_time_ms": round((time.perf_counter() - start) * 1000),
    }


def select_within_budget(chunks: list[dict]) -> list[dict]:
    """Mark which retrieved chunks fit the shared context budget, in rank order.

    A chunk that does not fit is left out whole rather than shortened, because a cut-off
    provision could change its meaning. Both RAG modes use this same rule and budget.
    """
    used = 0
    for chunk in chunks:
        fits = used + chunk["estimated_tokens"] <= settings.rag_context_token_budget
        chunk["included_in_prompt"] = fits
        chunk["excluded_reason"] = None if fits else "Exceeds remaining context budget"
        if fits:
            used += chunk["estimated_tokens"]
    return [chunk for chunk in chunks if chunk["included_in_prompt"]]

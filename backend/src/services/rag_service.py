import re
import time

from fastapi import status

from src.config.settings import settings
from src.prompts import rag_prompts
from src.schemas.chat_schema import ChatData, ChatRequest, Citation, SelectedRevision
from src.services import document_service, ollama_service, retrieval_service, version_service
from src.utils.exceptions import AppException

CITATION_GROUP_RE = re.compile(r"\[([^\[\]]*S\d+[^\[\]]*)\]")
SOURCE_ID_RE = re.compile(r"S(\d+)")
# The missing-information sentence followed by any citation markers the model attached to it.
INSUFFICIENT_WITH_MARKERS_RE = re.compile(
    re.escape(rag_prompts.INSUFFICIENT_CONTEXT_ANSWER.rstrip(".")) + r"\.?(\s*,?\s*\[[^\[\]]*S\d+[^\[\]]*\])+"
)


def drop_markers_on_missing_information(answer: str) -> str:
    """Remove identifiers attached to the missing-information sentence.

    That sentence makes no claim, so a source cannot support it; the model sometimes appends
    identifiers to it anyway, which would show unrelated sources as citations.
    """
    return INSUFFICIENT_WITH_MARKERS_RE.sub(rag_prompts.INSUFFICIENT_CONTEXT_ANSWER, answer)


def support_status(mode: str, answer: str, citations: list) -> str:
    """not_applicable (no documents used), supported (at least one valid citation), no_answer
    (only says the sources are insufficient) or unsupported (an answer without any citation)."""
    if mode == "without_rag":
        return "not_applicable"
    if citations:
        return "supported"
    if answer.strip().rstrip(".") == rag_prompts.INSUFFICIENT_CONTEXT_ANSWER.rstrip("."):
        return "no_answer"
    return "unsupported"


def extract_citations(answer: str, sources: list[dict]) -> tuple[list[Citation], list[str]]:
    """Map [S1]-style identifiers in the answer to the sources actually supplied.

    Only identifiers are validated: a valid citation does not prove that the source
    supports the sentence it is attached to.
    """
    sources_by_id = {source["source_id"]: source for source in sources}
    cited: list[str] = []
    for group in CITATION_GROUP_RE.findall(answer):
        for number in SOURCE_ID_RE.findall(group):
            source_id = f"S{number}"
            if source_id not in cited:
                cited.append(source_id)

    citations = [
        Citation(
            source_id=source_id,
            chunk_id=sources_by_id[source_id]["chunk_id"],
            section_label=sources_by_id[source_id]["section_label"],
            revision_label=sources_by_id[source_id].get("revision_label"),
            provenance=sources_by_id[source_id]["provenance"],
        )
        for source_id in cited
        if source_id in sources_by_id
    ]
    invalid = [source_id for source_id in cited if source_id not in sources_by_id]
    return citations, invalid


async def answer_question(request: ChatRequest) -> ChatData:
    # Starts before any inference so queue time behind the shared inference lock is included.
    start = time.perf_counter()
    # Revisions come from the last indexing run; without a revision number the latest is used.
    catalog = document_service.require_catalog()
    revisions = {item.revision: item for item in catalog.revisions}
    selected = revisions.get(request.revision or catalog.revisions[-1].revision)
    if selected is None:
        raise AppException(
            f"Revision {request.revision} does not exist. Available revisions: "
            f"{', '.join(str(number) for number in revisions)}",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    revision_label = selected.label

    retrieval = None
    sources: list[dict] = []
    version_resolution = None

    if request.mode == "without_rag":
        prompt = rag_prompts.build_no_context_prompt(request.question, revision_label)
    else:
        if request.mode == "standard_rag":
            # All chunks of all documents are candidates; no revision filtering.
            retrieval = await retrieval_service.retrieve(
                request.question, settings.chroma_collection_name
            )
        else:
            retrieval = await retrieval_service.retrieve(
                request.question,
                settings.chroma_revision_collection_name,
                where={"revision": selected.revision},
            )
            version_resolution = version_service.describe_revision(
                selected, {document.document_id: document for document in catalog.documents}
            )

        sources = retrieval_service.select_within_budget(retrieval["chunks"])
        # Source identifiers are assigned here, not by the model, so citations can be checked.
        for number, source in enumerate(sources, start=1):
            source["source_id"] = f"S{number}"
        prompt = rag_prompts.build_grounded_prompt(request.question, revision_label, sources)

    generation = await ollama_service.generate_response(prompt, rag_prompts.SYSTEM_PROMPT)
    answer = drop_markers_on_missing_information(generation.text.strip())
    citations, invalid_citations = extract_citations(answer, sources)

    return ChatData(
        question=request.question,
        answer=answer,
        support_status=support_status(request.mode, answer, citations),
        mode=request.mode,
        selected_revision=SelectedRevision(revision=selected.revision, label=revision_label),
        generation_model=generation.model,
        embedding_model=settings.ollama_embedding_model if retrieval else None,
        citations=citations,
        invalid_citations=invalid_citations,
        retrieved_chunks=[
            {**chunk, "source_id": chunk.get("source_id")}
            for chunk in (retrieval["chunks"] if retrieval else [])
        ],
        retrieval_collection=retrieval["collection"] if retrieval else None,
        retrieval_filter=retrieval["filter"] if retrieval else None,
        version_resolution=version_resolution,
        prompt_tokens=generation.prompt_tokens,
        output_tokens=generation.output_tokens,
        retrieval_time_ms=retrieval["retrieval_time_ms"] if retrieval else None,
        generation_time_ms=generation.response_time_ms,
        total_response_time_ms=round((time.perf_counter() - start) * 1000),
    )

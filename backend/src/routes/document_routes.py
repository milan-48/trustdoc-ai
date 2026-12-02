from fastapi import APIRouter

from src.controllers import document_controller
from src.schemas.common_schema import ApiResponse
from src.schemas.document_schema import (
    DocumentChunksData,
    DocumentSummary,
    IndexResultData,
    SourcePagesData,
    SourcePagesRequest,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=ApiResponse[list[DocumentSummary]])
def list_documents() -> ApiResponse[list[DocumentSummary]]:
    return document_controller.list_documents()


@router.post("/index", response_model=ApiResponse[IndexResultData])
async def index_documents() -> ApiResponse[IndexResultData]:
    return await document_controller.index_documents()


@router.get("/{document_id}/chunks", response_model=ApiResponse[DocumentChunksData])
def get_document_chunks(document_id: str) -> ApiResponse[DocumentChunksData]:
    return document_controller.get_document_chunks(document_id)


# A plain def: page rendering is CPU work, so FastAPI runs it in a worker thread.
@router.post("/source-pages", response_model=ApiResponse[SourcePagesData])
def get_source_pages(request: SourcePagesRequest) -> ApiResponse[SourcePagesData]:
    return document_controller.get_source_pages(request)

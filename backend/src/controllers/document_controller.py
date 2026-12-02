from src.schemas.common_schema import ApiResponse
from src.schemas.document_schema import (
    DocumentChunksData,
    DocumentSummary,
    IndexResultData,
    SourcePagesData,
    SourcePagesRequest,
)
from src.services import document_service, source_page_service


def list_documents() -> ApiResponse[list[DocumentSummary]]:
    documents = document_service.list_documents()
    return ApiResponse[list[DocumentSummary]](
        success=True, message="Documents retrieved", data=documents
    )


async def index_documents() -> ApiResponse[IndexResultData]:
    result = await document_service.index_documents()
    if result.failed_documents:
        message = f"Indexing finished with {len(result.failed_documents)} failed document(s)"
    else:
        message = "Documents indexed"
    return ApiResponse[IndexResultData](success=True, message=message, data=result)


def get_document_chunks(document_id: str) -> ApiResponse[DocumentChunksData]:
    data = document_service.get_document_chunks(document_id)
    return ApiResponse[DocumentChunksData](success=True, message="Chunks retrieved", data=data)


def get_source_pages(request: SourcePagesRequest) -> ApiResponse[SourcePagesData]:
    data = source_page_service.get_source_pages(request)
    return ApiResponse[SourcePagesData](success=True, message="Source pages rendered", data=data)

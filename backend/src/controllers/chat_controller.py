from src.schemas.chat_schema import ChatData, ChatOptionsData, ChatRequest
from src.schemas.common_schema import ApiResponse
from src.services import document_service, rag_service


async def ask(request: ChatRequest) -> ApiResponse[ChatData]:
    data = await rag_service.answer_question(request)
    return ApiResponse[ChatData](success=True, message="Answer generated", data=data)


def get_options() -> ApiResponse[ChatOptionsData]:
    data = document_service.get_chat_options()
    return ApiResponse[ChatOptionsData](success=True, message="Chat options retrieved", data=data)

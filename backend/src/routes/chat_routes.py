from fastapi import APIRouter

from src.controllers import chat_controller
from src.schemas.chat_schema import ChatData, ChatOptionsData, ChatRequest
from src.schemas.common_schema import ApiResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ApiResponse[ChatData])
async def ask(request: ChatRequest) -> ApiResponse[ChatData]:
    return await chat_controller.ask(request)


# Trust name, revisions and example questions for the chat page, derived from the dataset and
# the last indexing run, so the frontend has no document-specific values of its own.
@router.get("/options", response_model=ApiResponse[ChatOptionsData])
def get_options() -> ApiResponse[ChatOptionsData]:
    return chat_controller.get_options()

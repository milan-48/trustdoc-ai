from src.schemas.common_schema import ApiResponse
from src.schemas.ollama_schema import (
    EmbedData,
    EmbedRequest,
    GenerateData,
    GenerateRequest,
    OllamaStatusData,
)
from src.services import ollama_service


async def get_status() -> ApiResponse[OllamaStatusData]:
    status_data = await ollama_service.check_ollama_status()

    if not status_data.accessible:
        message = "Ollama server is not reachable"
    elif status_data.generation_model.installed and status_data.embedding_model.installed:
        message = "Ollama is running and required models are installed"
    else:
        message = "Ollama is running but required models are missing"

    return ApiResponse[OllamaStatusData](success=True, message=message, data=status_data)


async def generate(request: GenerateRequest) -> ApiResponse[GenerateData]:
    result = await ollama_service.generate_response(request.prompt)
    return ApiResponse[GenerateData](success=True, message="Response generated", data=result)


async def embed(request: EmbedRequest) -> ApiResponse[EmbedData]:
    result = await ollama_service.generate_embedding(request.text)
    return ApiResponse[EmbedData](success=True, message="Embedding generated", data=result)

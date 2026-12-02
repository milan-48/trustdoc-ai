from fastapi import APIRouter

from src.controllers import ollama_controller
from src.schemas.common_schema import ApiResponse
from src.schemas.ollama_schema import (
    EmbedData,
    EmbedRequest,
    GenerateData,
    GenerateRequest,
    OllamaStatusData,
)

router = APIRouter(prefix="/ollama", tags=["ollama"])


@router.get("/status", response_model=ApiResponse[OllamaStatusData])
async def status() -> ApiResponse[OllamaStatusData]:
    return await ollama_controller.get_status()


@router.post("/generate", response_model=ApiResponse[GenerateData])
async def generate(request: GenerateRequest) -> ApiResponse[GenerateData]:
    return await ollama_controller.generate(request)


@router.post("/embed", response_model=ApiResponse[EmbedData])
async def embed(request: EmbedRequest) -> ApiResponse[EmbedData]:
    return await ollama_controller.embed(request)

from typing import Annotated

from pydantic import BaseModel, StringConstraints

NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class GenerateRequest(BaseModel):
    prompt: NonEmptyText


class EmbedRequest(BaseModel):
    text: NonEmptyText


class ModelStatus(BaseModel):
    name: str
    # None when Ollama is unreachable and installation cannot be determined.
    installed: bool | None


class OllamaStatusData(BaseModel):
    accessible: bool
    generation_model: ModelStatus
    embedding_model: ModelStatus


class GenerateData(BaseModel):
    text: str
    model: str
    # Ollama's prompt_eval_count and eval_count; None if Ollama omits them.
    prompt_tokens: int | None
    output_tokens: int | None
    response_time_ms: int


class EmbedData(BaseModel):
    embedding: list[float]
    dimensions: int
    model: str
    response_time_ms: int

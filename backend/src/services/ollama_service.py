import asyncio
import time
from contextlib import contextmanager

import httpx
from fastapi import status
from langchain_ollama import OllamaEmbeddings, OllamaLLM
from ollama import ResponseError

from src.config.settings import settings
from src.schemas.ollama_schema import EmbedData, GenerateData, ModelStatus, OllamaStatusData
from src.utils.embedding_text import estimate_tokens
from src.utils.exceptions import AppException

# The laptop has 16 GB of unified memory shared by the OS, the app, and the model.
# Running embedding and generation at the same time could keep two models resident
# and compete for that memory, so every inference call waits for this lock.
# This is a per-process lock: it serializes requests within this backend only.
inference_lock = asyncio.Lock()


def normalize_model_name(name: str) -> str:
    # Ollama lists untagged models with ":latest" (e.g. "nomic-embed-text:latest").
    return name if ":" in name else f"{name}:latest"


async def get_available_models() -> list[str]:
    # LangChain has no model listing, so the installed models are read from Ollama's /api/tags.
    try:
        async with httpx.AsyncClient(
            base_url=settings.ollama_base_url, timeout=settings.ollama_timeout
        ) as client:
            response = await client.get("/api/tags")
            response.raise_for_status()
    except httpx.HTTPError:
        raise AppException("Ollama server is not reachable", status.HTTP_503_SERVICE_UNAVAILABLE)
    return [item["name"] for item in response.json().get("models", [])]


async def check_ollama_status() -> OllamaStatusData:
    generation_model = settings.ollama_generation_model
    embedding_model = settings.ollama_embedding_model

    try:
        installed_models = set(await get_available_models())
    except AppException:
        return OllamaStatusData(
            accessible=False,
            generation_model=ModelStatus(name=generation_model, installed=None),
            embedding_model=ModelStatus(name=embedding_model, installed=None),
        )

    return OllamaStatusData(
        accessible=True,
        generation_model=ModelStatus(
            name=generation_model,
            installed=normalize_model_name(generation_model) in installed_models,
        ),
        embedding_model=ModelStatus(
            name=embedding_model,
            installed=normalize_model_name(embedding_model) in installed_models,
        ),
    )


@contextmanager
def ollama_errors(model: str):
    """Translate errors from LangChain's Ollama classes into the API's error responses."""
    try:
        yield
    except (ConnectionError, httpx.ConnectError):
        raise AppException(
            f"Ollama server is not reachable at {settings.ollama_base_url}",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except httpx.TimeoutException:
        raise AppException(
            f"Ollama did not respond within {settings.ollama_timeout:g} seconds",
            status.HTTP_504_GATEWAY_TIMEOUT,
        )
    except ResponseError as error:
        # Report a missing model instead of pulling it: downloads are large and need approval.
        if error.status_code == status.HTTP_404_NOT_FOUND:
            raise AppException(
                f"Model '{model}' is not installed in Ollama", status.HTTP_503_SERVICE_UNAVAILABLE
            )
        raise AppException(f"Ollama returned an error: {error.error}", status.HTTP_502_BAD_GATEWAY)
    except httpx.RequestError:
        raise AppException("Communication with Ollama failed", status.HTTP_502_BAD_GATEWAY)


def keep_alive_seconds() -> int:
    """OLLAMA_KEEP_ALIVE (e.g. "1m") in seconds; LangChain's OllamaEmbeddings only accepts an int."""
    value = settings.ollama_keep_alive.strip()
    units = {"s": 1, "m": 60, "h": 3600}
    if value[-1:] in units:
        return int(value[:-1]) * units[value[-1]]
    return int(value)


def get_llm(json_format: bool = False) -> OllamaLLM:
    return OllamaLLM(
        model=settings.ollama_generation_model,
        base_url=settings.ollama_base_url,
        # Context length drives KV-cache memory; the output cap bounds generation time.
        num_ctx=settings.ollama_num_ctx,
        num_predict=settings.ollama_num_predict,
        num_thread=settings.ollama_num_thread,
        # Deterministic output keeps answers reproducible for evaluation.
        temperature=settings.ollama_temperature,
        # Unload the model shortly after use so memory is returned to the laptop.
        keep_alive=keep_alive_seconds(),
        # Metadata extraction asks for JSON; Ollama then constrains the output to valid JSON.
        format="json" if json_format else "",
        client_kwargs={"timeout": settings.ollama_timeout},
    )


def get_embeddings() -> OllamaEmbeddings:
    return OllamaEmbeddings(
        model=settings.ollama_embedding_model,
        base_url=settings.ollama_base_url,
        num_thread=settings.ollama_num_thread,
        keep_alive=keep_alive_seconds(),
        client_kwargs={"timeout": settings.ollama_timeout},
    )


def check_embedding_length(text: str) -> None:
    # LangChain cannot send Ollama's `truncate: false`, so Ollama would silently cut over-long
    # input. nomic-embed-text uses a WordPiece tokenizer in which every token covers at least
    # one character, so input of at most EMBEDDING_CONTEXT_TOKENS - 2 characters (two special
    # tokens are added) can never be truncated.
    if len(text) + 2 > settings.embedding_context_tokens:
        raise AppException(
            f"Text of {len(text)} characters could exceed the embedding model context of "
            f"{settings.embedding_context_tokens} tokens",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )


async def generate_response(
    prompt: str, system: str | None = None, json_format: bool = False
) -> GenerateData:
    if not prompt.strip():
        raise AppException("Prompt must not be empty", status.HTTP_400_BAD_REQUEST)

    # LangChain cannot send Ollama's `truncate: false`, and Ollama silently shortens a prompt that
    # does not fit (measured: a ~4,800-token prompt was cut to 2,050 tokens and still answered).
    # Ollama offers no token counting endpoint, so the prompt is checked with the conservative
    # characters / 3 estimate (real prompts here average about 3.75 characters per token). This
    # is an estimate, not a guarantee; digit-heavy text tokenizes more densely.
    prompt_limit = settings.ollama_num_ctx - settings.ollama_num_predict
    prompt_estimate = estimate_tokens((system or "") + prompt)
    if prompt_estimate > prompt_limit:
        raise AppException(
            f"The prompt (about {prompt_estimate} tokens) does not fit the "
            f"{prompt_limit} tokens available",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    model = settings.ollama_generation_model
    async with inference_lock:
        start = time.perf_counter()
        with ollama_errors(model):
            # LangChain forwards `system` to Ollama; when it is None the model's own default applies.
            params = {"system": system} if system else {}
            result = await get_llm(json_format).agenerate([prompt], **params)
        elapsed_ms = round((time.perf_counter() - start) * 1000)

    generation = result.generations[0][0]
    info = generation.generation_info or {}
    prompt_tokens = info.get("prompt_eval_count")
    return GenerateData(
        text=generation.text,
        model=model,
        prompt_tokens=prompt_tokens,
        output_tokens=info.get("eval_count"),
        response_time_ms=elapsed_ms,
    )


async def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed several texts in one Ollama request."""
    if not texts:
        return []
    for text in texts:
        check_embedding_length(text)
    model = settings.ollama_embedding_model
    async with inference_lock:
        with ollama_errors(model):
            return await get_embeddings().aembed_documents(texts)


async def generate_embedding(text: str) -> EmbedData:
    if not text.strip():
        raise AppException("Text must not be empty", status.HTTP_400_BAD_REQUEST)
    check_embedding_length(text)

    model = settings.ollama_embedding_model
    async with inference_lock:
        start = time.perf_counter()
        with ollama_errors(model):
            embedding = await get_embeddings().aembed_query(text)
        elapsed_ms = round((time.perf_counter() - start) * 1000)

    return EmbedData(
        embedding=embedding,
        dimensions=len(embedding),
        model=model,
        response_time_ms=elapsed_ms,
    )

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# LangChain can send traces of every prompt and response to the LangSmith cloud service when
# these variables are set in the environment. Inference must stay local, so tracing is forced
# off for this process regardless of the shell environment.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

# Resolve .env relative to the backend folder so settings load the same way
# regardless of the directory the server is started from.
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TrustDoc AI"
    app_env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    frontend_url: str = "http://localhost:3000"

    # No defaults: .env is the single source of truth for model and resource settings,
    # so a missing value fails at startup instead of silently using a different model.
    ollama_base_url: str
    ollama_generation_model: str
    ollama_embedding_model: str
    ollama_num_ctx: int
    ollama_num_predict: int
    ollama_num_thread: int
    ollama_temperature: float
    ollama_keep_alive: str
    ollama_timeout: float

    # Paths are relative to the backend folder unless absolute (see resolve_path).
    dataset_manifest_path: str
    processed_data_dir: str
    chroma_persist_dir: str
    chroma_collection_name: str
    chroma_revision_collection_name: str
    # Context length of the embedding model, as reported by `ollama show nomic-embed-text`.
    embedding_context_tokens: int
    # LangChain RecursiveCharacterTextSplitter settings, in characters. CHUNK_SIZE plus the
    # embedding header must stay within EMBEDDING_CONTEXT_TOKENS characters (checked at indexing).
    chunk_size: int
    chunk_overlap: int

    # Retrieval and prompt budget, shared by Standard RAG and Version-Aware RAG.
    rag_top_k: int
    # Estimated tokens of retrieved text allowed in one prompt. Must leave room in OLLAMA_NUM_CTX
    # for the instructions, the question and OLLAMA_NUM_PREDICT generated tokens.
    rag_context_token_budget: int


def resolve_path(path: str) -> Path:
    return BACKEND_ROOT / path


settings = Settings()

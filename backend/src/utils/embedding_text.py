# nomic-embed-text is trained with task prefixes. Stored chunks are embedded as documents and
# user questions as queries; using the matching prefixes places both in the same embedding space.
DOCUMENT_EMBEDDING_PREFIX = "search_document: "
QUERY_EMBEDDING_PREFIX = "search_query: "


def estimate_tokens(text: str) -> int:
    # ~3 characters per token is conservative for the legal prose in these prompts (they average
    # about 3.75 characters per qwen2.5 token). Used for the shared RAG context budget and the
    # prompt-size check before generation; it is an estimate, not an exact count.
    return -(-len(text) // 3)

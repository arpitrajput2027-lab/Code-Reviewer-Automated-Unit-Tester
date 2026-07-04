"""
Embedding provider selection — fully swappable via EMBEDDING_PROVIDER env var.
- google: GoogleGenerativeAIEmbeddings (embedding-001)
- sentence_transformer: local all-MiniLM-L6-v2 via HuggingFaceEmbeddings
"""
from functools import lru_cache

from app.core.config import get_settings

settings = get_settings()


@lru_cache
def get_embeddings():
    provider = settings.EMBEDDING_PROVIDER.lower()

    if provider == "google":
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        return GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=settings.GOOGLE_API_KEY,
        )

    if provider == "sentence_transformer":
        from langchain_community.embeddings import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    raise ValueError(f"Unknown EMBEDDING_PROVIDER: {provider}")

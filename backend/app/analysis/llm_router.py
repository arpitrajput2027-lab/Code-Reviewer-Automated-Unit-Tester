"""
LLM routing: Groq (fast/cheap) for bulk per-chunk work, Gemini for
long-context summary/reduce steps — configurable per-call via `task_type`,
with automatic fallback to the other provider on error/timeout.

    llm = get_llm(task_type="bulk")     # -> primary (default: groq)
    llm = get_llm(task_type="summary")  # -> gemini (larger context window)
"""
import logging
from functools import lru_cache

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

# task_type -> preferred provider
TASK_PROVIDER_MAP = {
    "bulk": settings.LLM_PROVIDER_PRIMARY,      # per-chunk bug/review passes
    "summary": "gemini",                         # long-context reduce step
}


@lru_cache
def _groq_llm():
    from langchain_groq import ChatGroq
    return ChatGroq(api_key=settings.GROQ_API_KEY, model=settings.GROQ_MODEL, temperature=0.2)


@lru_cache
def _gemini_llm():
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0.2,
    )


def _by_name(name: str):
    if name == "groq":
        return _groq_llm()
    if name == "gemini":
        return _gemini_llm()
    raise ValueError(f"Unknown LLM provider: {name}")


def get_llm(task_type: str = "bulk"):
    """Returns the preferred LLM for a task_type. Does NOT do fallback —
    use `invoke_with_fallback` for automatic failover."""
    provider = TASK_PROVIDER_MAP.get(task_type, settings.LLM_PROVIDER_PRIMARY)
    return _by_name(provider)


def invoke_with_fallback(task_type: str, prompt: str) -> str:
    """Invokes the preferred provider for a task_type; on failure/timeout,
    retries once with the configured fallback provider."""
    primary_name = TASK_PROVIDER_MAP.get(task_type, settings.LLM_PROVIDER_PRIMARY)
    fallback_name = settings.LLM_PROVIDER_FALLBACK if primary_name != settings.LLM_PROVIDER_FALLBACK else (
        "groq" if primary_name == "gemini" else "gemini"
    )

    try:
        llm = _by_name(primary_name)
        return llm.invoke(prompt).content
    except Exception as e:
        logger.warning("LLM provider '%s' failed (%s); falling back to '%s'", primary_name, e, fallback_name)
        llm = _by_name(fallback_name)
        return llm.invoke(prompt).content

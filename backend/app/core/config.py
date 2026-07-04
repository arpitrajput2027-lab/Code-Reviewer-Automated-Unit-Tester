"""
Centralized application settings, loaded from environment variables / .env.
Every provider choice (embeddings, LLMs) is driven from here so business logic
never hardcodes a provider.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # GitHub OAuth
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_CALLBACK_URL: str = "http://localhost:8000/auth/github/callback"

    # LLM providers
    GROQ_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""
    EMBEDDING_PROVIDER: str = "google"          # google | sentence_transformer
    LLM_PROVIDER_PRIMARY: str = "groq"          # groq | gemini
    LLM_PROVIDER_FALLBACK: str = "gemini"
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # Security
    TOKEN_ENCRYPTION_KEY: str = ""
    JWT_SECRET: str = "dev-secret-change-me"
    JWT_EXPIRE_MINUTES: int = 1440

    # Storage
    CHROMA_PERSIST_DIR: str = "./chroma_store"
    DATABASE_URL: str = "sqlite:///./app.db"

    # Frontend
    FRONTEND_URL: str = "http://localhost:5173"

    # Misc
    MAX_FILE_SIZE_BYTES: int = 500_000
    ANALYSIS_RATE_LIMIT_PER_HOUR: int = 5

    # File filtering
    IGNORED_DIRS: set[str] = {
        ".git", "node_modules", "dist", "build", "__pycache__",
        ".venv", "venv", ".next", ".cache", "vendor", ".idea", ".vscode",
    }
    IGNORED_EXTENSIONS: set[str] = {
        ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".bmp",
        ".mp4", ".mp3", ".wav", ".avi", ".mov",
        ".zip", ".tar", ".gz", ".7z", ".rar",
        ".woff", ".woff2", ".ttf", ".eot",
        ".pdf", ".exe", ".dll", ".so", ".bin",
        ".lock",
    }
    IGNORED_FILENAMES: set[str] = {
        "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
        "Cargo.lock", "composer.lock",
    }


@lru_cache
def get_settings() -> Settings:
    return Settings()

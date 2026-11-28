from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    cors_origins: str = "http://localhost:3000,https://biesci.vercel.app"

    # Supabase PostgreSQL + Auth + Storage
    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "exam-papers"
    jwt_secret_key: str = "biesci-dev-jwt-secret-key-change-in-production"
    supabase_jwt_secret: str = ""

    # OpenRouter Primary (100% Google Gemini 4 + Embedding-2 via OpenRouter)
    llm_provider: str = "auto"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_vision_model: str = "google/gemini-4-hydrogen"
    openrouter_reasoning_model: str = "google/gemini-4-argon"
    openrouter_embedding_model: str = "google/gemini-embedding-2"
    openrouter_fallback_vision_model: str = "google/gemini-3.8-flash"
    openrouter_fallback_free_model: str = "google/gemma-4-31b-it:free"

    # Secondary Failover: Google AI Studio Free Tier & Groq
    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    gemini_vision_model: str = "gemini-4-hydrogen"
    gemini_text_model: str = "gemini-4-hydrogen"

    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_text_model: str = "llama-3.3-70b-versatile"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def active_llm_provider(self) -> str:
        if self.llm_provider == "openrouter" and self.openrouter_api_key:
            return "openrouter"
        if self.llm_provider == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.llm_provider == "groq" and self.groq_api_key:
            return "groq"
        if self.llm_provider == "auto":
            if self.openrouter_api_key:
                return "openrouter"
            if self.gemini_api_key:
                return "gemini"
            if self.groq_api_key:
                return "groq"
        return "heuristic"


@lru_cache
def get_settings() -> Settings:
    return Settings()


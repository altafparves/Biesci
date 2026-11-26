from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=".env",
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

    # Multi-Provider LLM & Vision OCR (OpenRouter :free + Gemini Free Tier + Fallback)
    llm_provider: str = "auto"

    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_vision_model: str = "qwen/qwen2.5-vl-72b-instruct:free"
    openrouter_text_model: str = "google/gemma-3-27b-it:free"

    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    gemini_vision_model: str = "gemini-2.5-flash"
    gemini_text_model: str = "gemini-2.5-flash"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def active_llm_provider(self) -> str:
        if self.llm_provider == "openrouter" and self.openrouter_api_key:
            return "openrouter"
        if self.llm_provider == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.llm_provider == "auto":
            if self.openrouter_api_key:
                return "openrouter"
            if self.gemini_api_key:
                return "gemini"
        return "fallback"


@lru_cache
def get_settings() -> Settings:
    return Settings()

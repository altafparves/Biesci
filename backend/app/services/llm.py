from dataclasses import dataclass
from typing import Optional
from openai import AsyncOpenAI
from app.config import get_settings


@dataclass
class LLMTarget:
    provider: str
    client: Optional[AsyncOpenAI]
    vision_model: str
    text_model: str


def get_llm_targets() -> list[LLMTarget]:
    """Returns ordered OpenAI-compatible LLM targets (OpenRouter :free -> Gemini Free Tier -> deterministic fallback)."""
    settings = get_settings()
    targets: list[LLMTarget] = []

    if settings.llm_provider in ("auto", "openrouter") and settings.openrouter_api_key:
        targets.append(
            LLMTarget(
                provider="openrouter",
                client=AsyncOpenAI(
                    api_key=settings.openrouter_api_key,
                    base_url=settings.openrouter_base_url,
                    default_headers={
                        "HTTP-Referer": "https://biesci.vercel.app",
                        "X-Title": "Biesci Exam Intelligence",
                    },
                ),
                vision_model=settings.openrouter_vision_model,
                text_model=settings.openrouter_text_model,
            )
        )

    if settings.llm_provider in ("auto", "gemini") and settings.gemini_api_key:
        targets.append(
            LLMTarget(
                provider="gemini",
                client=AsyncOpenAI(
                    api_key=settings.gemini_api_key,
                    base_url=settings.gemini_base_url,
                ),
                vision_model=settings.gemini_vision_model,
                text_model=settings.gemini_text_model,
            )
        )

    targets.append(
        LLMTarget(
            provider="fallback",
            client=None,
            vision_model="deterministic-local-ocr",
            text_model="deterministic-local-classifier",
        )
    )
    return targets

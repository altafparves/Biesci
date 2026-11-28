"""AI infrastructure adapters (OpenRouter Gemini 4 + Multi-Provider Failover + Heuristics)."""

from app.infrastructure.ai.base import (
    ClassifiedTag,
    ClassifiedTagSet,
    GeneratedPracticeDraft,
    IEmbeddingService,
    ILlmService,
    IOcrService,
    RawExtractedQuestion,
)
from app.infrastructure.ai.heuristics import HeuristicAiEngine, cosine_similarity
from app.infrastructure.ai.multi_provider import MultiProviderAiAdapter, get_ai_adapter

__all__ = [
    "ClassifiedTag",
    "ClassifiedTagSet",
    "GeneratedPracticeDraft",
    "HeuristicAiEngine",
    "IEmbeddingService",
    "ILlmService",
    "IOcrService",
    "MultiProviderAiAdapter",
    "RawExtractedQuestion",
    "cosine_similarity",
    "get_ai_adapter",
]

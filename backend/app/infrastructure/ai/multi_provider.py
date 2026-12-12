import base64
from dataclasses import dataclass
import json
import logging
import re
from typing import Any, Optional
from openai import AsyncOpenAI
from app.config import Settings, get_settings
from app.infrastructure.ai.base import (
    ClassifiedTag,
    ClassifiedTagSet,
    GeneratedPracticeDraft,
    RawExtractedQuestion,
)
from app.infrastructure.ai.heuristics import CONFIDENCE_THRESHOLD, HeuristicAiEngine
from app.infrastructure.ai.prompts import (
    CLASSIFICATION_SYSTEM_PROMPT,
    OCR_SYSTEM_PROMPT,
    PRACTICE_SYSTEM_PROMPT,
    build_classification_user_prompt,
    build_ocr_user_prompt,
    build_practice_user_prompt,
)

logger = logging.getLogger(__name__)

JSON_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


@dataclass
class ProviderTarget:
    name: str
    client: Optional[AsyncOpenAI]
    vision_model: str
    reasoning_model: str
    embedding_model: Optional[str] = None


def parse_json_payload(raw_content: str) -> dict[str, Any]:
    text = (raw_content or "").strip()
    fence = JSON_FENCE_RE.search(text)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object from LLM response")
    return parsed


class MultiProviderAiAdapter:
    """
    Unified AI adapter implementing IOcrService, ILlmService, and IEmbeddingService.
    Primary route: OpenRouter Option 1 cost-optimized multi-vendor stack:
      - Vision OCR & 5-Tag Classification: google/gemini-2.5-flash-lite
      - Deep Reasoning & Practice Generation: deepseek/deepseek-v4.1-flash
      - Vector Embeddings: qwen/qwen3-embedding-8b
    Automatic Failover Chain:
      OpenRouter Primary -> OpenRouter Secondary/Free -> Gemini AI Studio Free Tier -> Groq -> HeuristicAiEngine
    """

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings
        self._heuristic = HeuristicAiEngine()

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    def get_provider_chain(self) -> list[ProviderTarget]:
        s = self.settings
        chain: list[ProviderTarget] = []

        if s.llm_provider in ("auto", "openrouter") and s.openrouter_api_key:
            or_client = AsyncOpenAI(
                api_key=s.openrouter_api_key,
                base_url=s.openrouter_base_url,
                default_headers={
                    "HTTP-Referer": "https://biesci.vercel.app",
                    "X-Title": "Biesci Exam Intelligence",
                },
                timeout=35.0,
            )
            # 1. OpenRouter Primary: Option 1 Multi-Vendor Stack
            chain.append(
                ProviderTarget(
                    name="openrouter-primary",
                    client=or_client,
                    vision_model=s.openrouter_vision_model,
                    reasoning_model=s.openrouter_reasoning_model,
                    embedding_model=s.openrouter_embedding_model,
                )
            )
            # 2. OpenRouter Secondary Fallback: Gemini 3.1 Flash Lite / Gemini 2.5 Flash Lite / OpenAI Embed Small
            chain.append(
                ProviderTarget(
                    name="openrouter-secondary",
                    client=or_client,
                    vision_model=s.openrouter_fallback_vision_model,
                    reasoning_model=s.openrouter_vision_model,
                    embedding_model="openai/text-embedding-3-small",
                )
            )
            # 3. OpenRouter Free Fallback: Gemma 4 + Nemotron Free Embed
            chain.append(
                ProviderTarget(
                    name="openrouter-free",
                    client=or_client,
                    vision_model=s.openrouter_fallback_free_model,
                    reasoning_model=s.openrouter_fallback_free_model,
                    embedding_model="nvidia/nemotron-3.5-embed-8b:free",
                )
            )

        if s.llm_provider in ("auto", "gemini") and s.gemini_api_key:
            chain.append(
                ProviderTarget(
                    name="gemini-free-tier",
                    client=AsyncOpenAI(
                        api_key=s.gemini_api_key,
                        base_url=s.gemini_base_url,
                        timeout=35.0,
                    ),
                    vision_model=s.gemini_vision_model,
                    reasoning_model=s.gemini_text_model,
                    embedding_model="gemini-embedding-2",
                )
            )

        if s.llm_provider in ("auto", "groq") and s.groq_api_key:
            chain.append(
                ProviderTarget(
                    name="groq-free-tier",
                    client=AsyncOpenAI(
                        api_key=s.groq_api_key,
                        base_url=s.groq_base_url,
                        timeout=30.0,
                    ),
                    vision_model=s.groq_text_model,
                    reasoning_model=s.groq_text_model,
                    embedding_model=None,
                )
            )

        chain.append(
            ProviderTarget(
                name="heuristic",
                client=None,
                vision_model="heuristic-local-ocr",
                reasoning_model="heuristic-local-llm",
                embedding_model="heuristic-ngram-128",
            )
        )
        return chain

    async def extract_questions_from_document(
        self,
        *,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        raw_text: str = "",
    ) -> list[RawExtractedQuestion]:
        user_prompt = build_ocr_user_prompt(filename, raw_text)
        is_image = mime_type.startswith("image/") and bool(file_bytes)

        for target in self.get_provider_chain():
            if target.client is None:
                break
            try:
                user_content: Any
                if is_image:
                    b64 = base64.b64encode(file_bytes).decode("ascii")
                    user_content = [
                        {"type": "text", "text": user_prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                        },
                    ]
                else:
                    user_content = user_prompt

                resp = await target.client.chat.completions.create(
                    model=target.vision_model,
                    messages=[
                        {"role": "system", "content": OCR_SYSTEM_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                    temperature=0.1,
                )
                content = resp.choices[0].message.content or ""
                data = parse_json_payload(content)
                if data.get("isExamPaper") is False:
                    # The model looked at the document and says it is not an exam. Do not fall back to
                    # the heuristic extractor, which would turn any text into "questions".
                    return []
                raw_qs = data.get("questions") or []
                if raw_qs:
                    return [
                        RawExtractedQuestion(
                            question_number=int(q.get("questionNumber") or (i + 1)),
                            number_label=str(q.get("numberLabel") or f"Question {i + 1}"),
                            text=str(q.get("text") or "").strip(),
                            layout_metadata=dict(q.get("layoutMetadata") or {"provider": target.name}),
                        )
                        for i, q in enumerate(raw_qs)
                        if str(q.get("text") or "").strip()
                    ]
            except Exception as exc:
                logger.warning("OCR failover from %s (%s): %s", target.name, target.vision_model, exc)

        return await self._heuristic.extract_questions_from_document(
            file_bytes=file_bytes,
            filename=filename,
            mime_type=mime_type,
            raw_text=raw_text,
        )

    async def classify_question_tags(
        self,
        *,
        question_text: str,
        course_name: str,
        filename_meta: dict[str, Any],
        known_topics: list[str],
    ) -> ClassifiedTagSet:
        user_prompt = build_classification_user_prompt(
            question_text=question_text,
            course_name=course_name,
            filename_meta=filename_meta,
            known_topics=known_topics,
        )
        for target in self.get_provider_chain():
            if target.client is None:
                break
            try:
                resp = await target.client.chat.completions.create(
                    model=target.vision_model,
                    messages=[
                        {"role": "system", "content": CLASSIFICATION_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.1,
                )
                data = parse_json_payload(resp.choices[0].message.content or "")

                def _parse_tag(key: str, default_label: str, default_val: str) -> ClassifiedTag:
                    raw = data.get(key) or {}
                    conf = max(0, min(100, int(raw.get("confidence", 85))))
                    return ClassifiedTag(
                        label=str(raw.get("label") or default_label),
                        value=str(raw.get("value") or default_val),
                        confidence=conf,
                        low_confidence=bool(raw.get("lowConfidence", conf < CONFIDENCE_THRESHOLD)) or conf < CONFIDENCE_THRESHOLD,
                    )

                return ClassifiedTagSet(
                    course=_parse_tag("course", "Course", course_name),
                    topic=_parse_tag("topic", "Topic", known_topics[0] if known_topics else "General"),
                    year=_parse_tag("year", "Year", str(filename_meta.get("year") or "2025")),
                    lecturer=_parse_tag("lecturer", "Lecturer", str(filename_meta.get("lecturer") or "Unknown")),
                    type=_parse_tag("type", "Type", "Essay"),
                )
            except Exception as exc:
                logger.warning("Classification failover from %s (%s): %s", target.name, target.vision_model, exc)

        return await self._heuristic.classify_question_tags(
            question_text=question_text,
            course_name=course_name,
            filename_meta=filename_meta,
            known_topics=known_topics,
        )

    async def generate_practice_questions(
        self,
        *,
        course_name: str,
        dossier: Optional[dict[str, Any]],
        topics: list[str],
        count: int,
        corpus_questions: list[str],
    ) -> list[GeneratedPracticeDraft]:
        user_prompt = build_practice_user_prompt(
            course_name=course_name,
            dossier=dossier,
            topics=topics,
            count=count,
            corpus_questions=corpus_questions,
        )
        for target in self.get_provider_chain():
            if target.client is None:
                break
            try:
                resp = await target.client.chat.completions.create(
                    model=target.reasoning_model,
                    messages=[
                        {"role": "system", "content": PRACTICE_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.4,
                )
                data = parse_json_payload(resp.choices[0].message.content or "")
                items = data.get("items") or []
                if items:
                    drafts: list[GeneratedPracticeDraft] = []
                    for i, it in enumerate(items[:count]):
                        drafts.append(
                            GeneratedPracticeDraft(
                                number_label=str(it.get("numberLabel") or f"Q{i + 1}"),
                                prompt=str(it.get("prompt") or "").strip(),
                                topic=str(it.get("topic") or (topics[0] if topics else "General")),
                                figure_label=it.get("figureLabel"),
                                table=it.get("table"),
                                choices=it.get("choices"),
                                model_answer=str(it.get("modelAnswer") or "See course notes.").strip(),
                            )
                        )
                    if drafts:
                        return drafts
            except Exception as exc:
                logger.warning("Practice generation failover from %s (%s): %s", target.name, target.reasoning_model, exc)

        return await self._heuristic.generate_practice_questions(
            course_name=course_name,
            dossier=dossier,
            topics=topics,
            count=count,
            corpus_questions=corpus_questions,
        )

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        for target in self.get_provider_chain():
            if target.client is None or not target.embedding_model:
                continue
            try:
                resp = await target.client.embeddings.create(
                    model=target.embedding_model,
                    input=texts,
                )
                vectors = [list(item.embedding) for item in resp.data]
                if len(vectors) == len(texts) and all(vectors):
                    return vectors
            except Exception as exc:
                logger.warning("Embedding failover from %s (%s): %s", target.name, target.embedding_model, exc)

        return await self._heuristic.embed_texts(texts)

    async def embed_query(self, query: str) -> list[float]:
        vectors = await self.embed_texts([query])
        return vectors[0] if vectors else []


_adapter_singleton: Optional[MultiProviderAiAdapter] = None


def get_ai_adapter() -> MultiProviderAiAdapter:
    global _adapter_singleton
    if _adapter_singleton is None:
        _adapter_singleton = MultiProviderAiAdapter()
    return _adapter_singleton

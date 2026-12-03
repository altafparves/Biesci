from dataclasses import dataclass, field
from typing import Any, Optional, Protocol, runtime_checkable


@dataclass
class RawExtractedQuestion:
    question_number: int
    number_label: str
    text: str
    layout_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ClassifiedTag:
    label: str
    value: str
    confidence: int
    low_confidence: bool = False


@dataclass
class ClassifiedTagSet:
    course: ClassifiedTag
    topic: ClassifiedTag
    year: ClassifiedTag
    lecturer: ClassifiedTag
    type: ClassifiedTag

    @property
    def has_low_confidence(self) -> bool:
        return any(
            t.low_confidence
            for t in (self.course, self.topic, self.year, self.lecturer, self.type)
        )


@dataclass
class GeneratedPracticeDraft:
    number_label: str
    prompt: str
    topic: str
    model_answer: str
    figure_label: Optional[str] = None
    table: Optional[dict[str, Any]] = None
    choices: Optional[list[dict[str, Any]]] = None


@runtime_checkable
class IOcrService(Protocol):
    async def extract_questions_from_document(
        self,
        *,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        raw_text: str = "",
    ) -> list[RawExtractedQuestion]: ...


@runtime_checkable
class ILlmService(Protocol):
    async def classify_question_tags(
        self,
        *,
        question_text: str,
        course_name: str,
        filename_meta: dict[str, Any],
        known_topics: list[str],
    ) -> ClassifiedTagSet: ...

    async def generate_practice_questions(
        self,
        *,
        course_name: str,
        dossier: Optional[dict[str, Any]],
        topics: list[str],
        count: int,
        corpus_questions: list[str],
    ) -> list[GeneratedPracticeDraft]: ...


@runtime_checkable
class IEmbeddingService(Protocol):
    async def embed_texts(self, texts: list[str]) -> list[list[float]]: ...

    async def embed_query(self, query: str) -> list[float]: ...

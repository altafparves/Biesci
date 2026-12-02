from datetime import date as dt_date
from typing import Optional
from pydantic import field_validator
from app.schemas.domain import (
    CamelModel,
    ExamContext,
    PredictedQuestion,
    TopicRow,
)


class UpsertExamContextRequest(CamelModel):
    exam_type: str = "Final"
    lecturer: str = ""
    date: str = ""
    syllabus: Optional[str] = None

    @field_validator("date")
    @classmethod
    def validate_iso_date(cls, v: str) -> str:
        stripped = (v or "").strip()
        if not stripped:
            return ""
        try:
            dt_date.fromisoformat(stripped)
        except ValueError as exc:
            raise ValueError("date must be an ISO YYYY-MM-DD string or empty") from exc
        return stripped


class TopicMapResponse(CamelModel):
    years: list[int]
    rows: list[TopicRow]


class PredictionsResponse(CamelModel):
    context: ExamContext
    prediction_total: int
    predictions: list[PredictedQuestion]


class RegenerateInsightResponse(CamelModel):
    type: str
    updated_count: int
    workspace_id: str

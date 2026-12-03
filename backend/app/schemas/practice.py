from datetime import datetime
from typing import Optional
from pydantic import Field
from app.schemas.domain import CamelModel, PracticeQuestion, SelfReportRating


class GeneratePracticeSetRequest(CamelModel):
    count: int = Field(default=5, ge=1, le=20)
    topics: list[str] = Field(default_factory=list)


class PracticeSetResponse(CamelModel):
    id: str
    workspace_id: str
    title: str
    target_topics: list[str]
    count: int
    created_at: datetime
    items: list[PracticeQuestion]


class PracticeAnswerResponse(CamelModel):
    id: str
    number_label: str
    model_answer: str
    correct_choice_id: Optional[str] = None


class UpdatePracticeRatingRequest(CamelModel):
    rating: SelfReportRating


class UpdatePracticeRatingResponse(CamelModel):
    item: PracticeQuestion
    rated_count: int
    total_count: int

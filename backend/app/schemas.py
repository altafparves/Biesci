from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Base Pydantic schema with camelCase JSON serialization matching src/lib/types.ts."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


FileStatus = Literal["done", "needs_review", "failed"]
SelfReportRating = Literal["understood", "unsure", "not_yet", "unrated"]
QuestionTypeLiteral = Literal["Essay", "Calculation", "Multiple choice"]
ExamTypeSliceLiteral = Literal["Final", "Midterm"]


class QuestionTag(CamelModel):
    label: str
    value: str
    confidence: int
    low_confidence: Optional[bool] = None


class QuestionTags(CamelModel):
    course: QuestionTag
    topic: QuestionTag
    year: QuestionTag
    lecturer: QuestionTag
    type: QuestionTag


class ExtractedQuestion(CamelModel):
    id: str
    number_label: str
    text: str
    tags: QuestionTags
    confirmed: bool = False


class ExamFile(CamelModel):
    id: str
    name: str
    year: int
    meta: str
    status: FileStatus
    error_reason: Optional[str] = None
    review_questions: Optional[list[ExtractedQuestion]] = None


class ExamContext(CamelModel):
    exam_type: str
    lecturer: str
    date: str
    days_left: int
    syllabus: Optional[str] = None


class TopicSlice(CamelModel):
    exam_type: ExamTypeSliceLiteral
    lecturer: str
    counts: dict[int, int]


class TopicRow(CamelModel):
    topic: str
    appears_every_year: bool
    counts: dict[int, int]
    slices: Optional[list[TopicSlice]] = None


class QuestionTypeSplit(CamelModel):
    type: QuestionTypeLiteral
    percentage: int


class LecturerDossier(CamelModel):
    lecturer: str
    years_detected_label: str
    avg_word_count: int
    question_types: list[QuestionTypeSplit]
    top_topics: list[str]
    signature_topics: list[str]


class PredictedQuestion(CamelModel):
    rank: int
    question: str
    topic: str
    frequency_label: str


class PracticeTable(CamelModel):
    headers: list[str]
    rows: list[list[str]]


class PracticeChoice(CamelModel):
    id: str
    text: str
    is_correct: Optional[bool] = None


class PracticeQuestion(CamelModel):
    id: str
    number_label: str
    prompt: str
    topic: str
    figure_label: Optional[str] = None
    table: Optional[PracticeTable] = None
    choices: Optional[list[PracticeChoice]] = None
    model_answer: str
    rating: SelfReportRating = "unrated"


class Workspace(CamelModel):
    id: str
    name: str
    question_count: int
    last_activity: str
    file_count: int
    ready: int
    needs_review: int
    failed: int
    context: ExamContext
    files: list[ExamFile]
    years: list[int]
    topic_map: list[TopicRow]
    dossiers: list[LecturerDossier]
    predictions: list[PredictedQuestion]
    prediction_total: Optional[int] = None
    practice_set: list[PracticeQuestion]


class SearchResult(CamelModel):
    workspace_id: str
    workspace_name: str
    kind: Literal["question", "insight"]
    text: str
    topic: Optional[str] = None
    year: Optional[int] = None
    lecturer: Optional[str] = None


class CreateWorkspaceRequest(CamelModel):
    name: str = "Untitled"
    file_names: list[str] = []


class UpdateWorkspaceRequest(CamelModel):
    name: Optional[str] = None
    context: Optional[ExamContext] = None

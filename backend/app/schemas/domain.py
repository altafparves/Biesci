from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

FileStatus = Literal["processing", "done", "needs_review", "failed"]
SelfReportRating = Literal["understood", "unsure", "not_yet", "unrated"]


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class QuestionTag(CamelModel):
    label: str
    value: str
    confidence: int = Field(ge=0, le=100)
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
    exam_type: str = "Final"
    lecturer: str = ""
    date: str = ""
    days_left: int = 0
    syllabus: Optional[str] = None


class TopicSlice(CamelModel):
    exam_type: Literal["Final", "Midterm"]
    lecturer: str
    counts: dict[int, int]


class TopicRow(CamelModel):
    topic: str
    appears_every_year: bool
    counts: dict[int, int]
    slices: Optional[list[TopicSlice]] = None


class QuestionTypeBreakdown(CamelModel):
    type: Literal["Essay", "Calculation", "Multiple choice"]
    percentage: int


class LecturerDossier(CamelModel):
    lecturer: str
    years_detected_label: str
    avg_word_count: int
    question_types: list[QuestionTypeBreakdown]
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
    question_count: int = 0
    last_activity: str = "Just now"
    file_count: int = 0
    ready: int = 0
    needs_review: int = 0
    failed: int = 0
    context: ExamContext
    files: list[ExamFile] = Field(default_factory=list)
    years: list[int] = Field(default_factory=list)
    topic_map: list[TopicRow] = Field(default_factory=list)
    dossiers: list[LecturerDossier] = Field(default_factory=list)
    predictions: list[PredictedQuestion] = Field(default_factory=list)
    prediction_total: Optional[int] = None
    practice_set: list[PracticeQuestion] = Field(default_factory=list)


class SearchResult(CamelModel):
    workspace_id: str
    workspace_name: str
    kind: Literal["question", "insight"]
    text: str
    topic: Optional[str] = None
    year: Optional[int] = None
    lecturer: Optional[str] = None


class CreateWorkspaceRequest(CamelModel):
    name: Optional[str] = "Untitled"
    file_names: list[str] = Field(default_factory=list)


class UpdateWorkspaceRequest(CamelModel):
    name: Optional[str] = None
    context: Optional[ExamContext] = None


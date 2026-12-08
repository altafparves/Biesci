from datetime import datetime, timezone
from typing import Any, Optional
import uuid
from sqlalchemy import Column, JSON, Text
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UserModel(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str = Field(default="")
    full_name: str = Field(default="Student")
    institution: str = Field(default="DTETI UGM")
    plan: str = Field(default="free")
    practice_month: str = Field(default="")
    practice_used: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now)


class WorkspaceModel(SQLModel, table=True):
    __tablename__ = "workspaces"

    id: str = Field(primary_key=True)
    user_id: Optional[str] = Field(default=None, foreign_key="users.id", index=True)
    name: str
    question_count_override: Optional[int] = Field(default=None)
    prediction_total: Optional[int] = Field(default=None)
    prediction_runs: int = Field(default=0)
    last_activity_at: datetime = Field(default_factory=utc_now, index=True)
    last_activity_label: str = Field(default="Just now")
    created_at: datetime = Field(default_factory=utc_now)


class ExamContextModel(SQLModel, table=True):
    __tablename__ = "exam_contexts"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True, unique=True)
    exam_type: str = Field(default="Final")
    lecturer: str = Field(default="")
    exam_date: str = Field(default="")
    days_left: int = Field(default=0)
    syllabus: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    updated_at: datetime = Field(default_factory=utc_now)


class SourceFileModel(SQLModel, table=True):
    __tablename__ = "source_files"

    id: str = Field(primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    name: str
    mime_type: str = Field(default="application/pdf")
    storage_path: Optional[str] = Field(default=None)
    year: int = Field(index=True)
    exam_type: str = Field(default="Final")
    lecturer: str = Field(default="")
    meta: str = Field(default="")
    status: str = Field(default="done")  # 'processing' | 'done' | 'needs_review' | 'failed'
    error_reason: Optional[str] = Field(default=None)
    raw_extracted_text: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    created_at: datetime = Field(default_factory=utc_now)


class QuestionModel(SQLModel, table=True):
    __tablename__ = "questions"

    id: str = Field(primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    source_file_id: str = Field(foreign_key="source_files.id", index=True)
    question_number: int = Field(default=1)
    number_label: str = Field(default="Question 1")
    text: str = Field(sa_column=Column(Text, nullable=False))
    layout_metadata: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    embedding: Optional[list[float]] = Field(default=None, sa_column=Column(JSON, nullable=True))
    confirmed: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utc_now)


class QuestionTagModel(SQLModel, table=True):
    __tablename__ = "question_tags"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    question_id: str = Field(foreign_key="questions.id", index=True)
    tag_key: str = Field(index=True)  # 'course' | 'topic' | 'year' | 'lecturer' | 'type'
    label: str
    value: str
    confidence: int = Field(default=95)
    low_confidence: bool = Field(default=False)
    confirmed: bool = Field(default=True)


class TopicStatModel(SQLModel, table=True):
    __tablename__ = "topic_stats"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    sort_order: int = Field(default=0)
    topic: str
    appears_every_year: bool = Field(default=False)
    counts_by_year: dict[str, int] = Field(default_factory=dict, sa_column=Column(JSON))
    slices_data: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))


class LecturerDossierModel(SQLModel, table=True):
    __tablename__ = "lecturer_dossiers"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    sort_order: int = Field(default=0)
    lecturer: str
    years_detected_label: str
    avg_word_count: int = Field(default=40)
    question_types: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    top_topics: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    signature_topics: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    computed_at: datetime = Field(default_factory=utc_now)


class PredictedQuestionModel(SQLModel, table=True):
    __tablename__ = "predicted_questions"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    rank: int = Field(default=1)
    question: str = Field(sa_column=Column(Text, nullable=False))
    topic: str
    frequency_label: str
    pattern_score: float = Field(default=0.8)
    computed_at: datetime = Field(default_factory=utc_now)


class PracticeSetModel(SQLModel, table=True):
    __tablename__ = "practice_sets"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    title: str = Field(default="Practice Set")
    target_topics: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utc_now)


class PracticeItemModel(SQLModel, table=True):
    __tablename__ = "practice_items"

    id: str = Field(primary_key=True)
    practice_set_id: str = Field(foreign_key="practice_sets.id", index=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    sort_order: int = Field(default=0)
    number_label: str
    prompt: str = Field(sa_column=Column(Text, nullable=False))
    topic: str
    figure_label: Optional[str] = Field(default=None)
    table_data: Optional[dict[str, Any]] = Field(default=None, sa_column=Column(JSON, nullable=True))
    choices_data: Optional[list[dict[str, Any]]] = Field(default=None, sa_column=Column(JSON, nullable=True))
    model_answer: str = Field(sa_column=Column(Text, nullable=False))
    rating: str = Field(default="unrated")


class ProcessingJobModel(SQLModel, table=True):
    __tablename__ = "processing_jobs"

    id: str = Field(default_factory=lambda: f"job-{uuid.uuid4().hex[:10]}", primary_key=True)
    workspace_id: str = Field(foreign_key="workspaces.id", index=True)
    job_type: str = Field(default="source_ingestion")
    status: str = Field(default="queued")  # 'queued' | 'running' | 'completed' | 'failed'
    progress_pct: int = Field(default=0)
    result_payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    error_message: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


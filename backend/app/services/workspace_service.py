from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Any, Optional
import uuid
from sqlmodel import Session, delete, or_, select
from app.infrastructure.db.models import (
    ExamContextModel,
    LecturerDossierModel,
    PracticeItemModel,
    PracticeSetModel,
    PredictedQuestionModel,
    ProcessingJobModel,
    QuestionModel,
    QuestionTagModel,
    SourceFileModel,
    TopicStatModel,
    WorkspaceModel,
)
from app.schemas.domain import (
    CreateWorkspaceRequest,
    ExamContext,
    ExamFile,
    ExtractedQuestion,
    LecturerDossier,
    PracticeChoice,
    PracticeQuestion,
    PracticeTable,
    PredictedQuestion,
    QuestionTag,
    QuestionTags,
    QuestionTypeBreakdown,
    TopicRow,
    TopicSlice,
    UpdateWorkspaceRequest,
    Workspace,
)

# The seeded account that requests without a token act as.
DEMO_USER_ID = "user-deva-demo"


def owned_by(user_id: str):
    """SQL filter for the workspaces a user may see. Rows without an owner belong to the demo account."""
    if user_id == DEMO_USER_ID:
        return or_(WorkspaceModel.user_id == user_id, WorkspaceModel.user_id.is_(None))  # type: ignore[union-attr]
    return WorkspaceModel.user_id == user_id


def can_access_workspace(ws_model: WorkspaceModel, user_id: str) -> bool:
    return ws_model.user_id == user_id or (ws_model.user_id is None and user_id == DEMO_USER_ID)


EXAM_KEYWORDS_RE = re.compile(
    r"\b(final|midterm|quiz|exam|uts|uas|paper|test|solutions?|semester|fall|spring)\b",
    re.IGNORECASE,
)
YEAR_TOKEN_RE = re.compile(r"\b(20\d{2}|\d{2})(?:[:/\-](20\d{2}|\d{2}))*\b")


def infer_course_name_from_filenames(file_names: list[str]) -> str:
    """US1 AC1: Auto-fills course name from the first uploaded filename when name is 'Untitled' or empty."""
    for raw_name in file_names:
        stem = Path(raw_name).stem
        tokens = re.split(r"[_\-\s\.]+", stem)
        cleaned: list[str] = []
        for tok in tokens:
            if not tok:
                continue
            if EXAM_KEYWORDS_RE.fullmatch(tok) or YEAR_TOKEN_RE.fullmatch(tok):
                continue
            cleaned.append(tok)
        if cleaned:
            candidate = " ".join(cleaned).strip()
            if candidate:
                return candidate.title() if candidate.islower() else candidate
    return "Untitled"


def slugify_workspace_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "workspace"
    return f"{slug}-{uuid.uuid4().hex[:6]}"


def safe_practice_table(raw: Any) -> Optional[PracticeTable]:
    """Coerce stored LLM table JSON into a valid PracticeTable, returning None if malformed."""
    if not isinstance(raw, dict):
        return None
    headers_raw = raw.get("headers") or raw.get("columns")
    rows_raw = raw.get("rows")
    if not isinstance(headers_raw, list) or not isinstance(rows_raw, list):
        return None
    try:
        headers = [str(h) for h in headers_raw]
        rows = [[str(cell) if cell is not None else "" for cell in row] for row in rows_raw if isinstance(row, list)]
        return PracticeTable(headers=headers, rows=rows)
    except Exception:
        return None


def safe_practice_choices(raw: Any) -> Optional[list[PracticeChoice]]:
    """Coerce stored LLM choices JSON into valid PracticeChoice items, skipping malformed entries."""
    if not isinstance(raw, list) or not raw:
        return None
    choices: list[PracticeChoice] = []
    for idx, item in enumerate(raw):
        if isinstance(item, dict):
            cid = str(item.get("id") or chr(97 + idx))
            text = str(item.get("text") or "").strip()
            is_correct = item.get("isCorrect") if "isCorrect" in item else item.get("is_correct")
            if text:
                choices.append(
                    PracticeChoice(
                        id=cid,
                        text=text,
                        is_correct=bool(is_correct) if is_correct is not None else None,
                    )
                )
        elif isinstance(item, str) and item.strip():
            choices.append(PracticeChoice(id=chr(97 + idx), text=item.strip(), is_correct=None))
    return choices or None


def hydrate_question_dto(session: Session, q: QuestionModel) -> ExtractedQuestion:
    tag_rows = session.exec(
        select(QuestionTagModel).where(QuestionTagModel.question_id == q.id)
    ).all()
    by_key = {t.tag_key: t for t in tag_rows}

    def _to_tag(key: str, default_label: str, default_val: str) -> QuestionTag:
        row = by_key.get(key)
        if row is None:
            return QuestionTag(label=default_label, value=default_val, confidence=95)
        return QuestionTag(
            label=row.label,
            value=row.value,
            confidence=row.confidence,
            low_confidence=True if row.low_confidence else None,
        )

    return ExtractedQuestion(
        id=q.id,
        number_label=q.number_label,
        text=q.text,
        tags=QuestionTags(
            course=_to_tag("course", "Course", "Course"),
            topic=_to_tag("topic", "Topic", "General"),
            year=_to_tag("year", "Year", "2025"),
            lecturer=_to_tag("lecturer", "Lecturer", "Lecturer"),
            type=_to_tag("type", "Type", "Essay"),
        ),
        confirmed=q.confirmed,
    )


def hydrate_workspace(session: Session, ws_model: WorkspaceModel) -> Workspace:
    ctx_model = session.exec(
        select(ExamContextModel).where(ExamContextModel.workspace_id == ws_model.id)
    ).first()
    context_dto = (
        ExamContext(
            exam_type=ctx_model.exam_type,
            lecturer=ctx_model.lecturer,
            date=ctx_model.exam_date,
            days_left=ctx_model.days_left,
            syllabus=ctx_model.syllabus,
        )
        if ctx_model
        else ExamContext()
    )

    file_models = session.exec(
        select(SourceFileModel)
        .where(SourceFileModel.workspace_id == ws_model.id)
        .order_by(SourceFileModel.year.desc(), SourceFileModel.id.asc())
    ).all()

    all_questions = session.exec(
        select(QuestionModel)
        .where(QuestionModel.workspace_id == ws_model.id)
        .order_by(QuestionModel.question_number.asc())
    ).all()

    questions_by_file: dict[str, list[QuestionModel]] = {}
    for q in all_questions:
        questions_by_file.setdefault(q.source_file_id, []).append(q)

    file_dtos: list[ExamFile] = []
    for fm in file_models:
        file_qs = questions_by_file.get(fm.id, [])
        unconfirmed = [
            hydrate_question_dto(session, q) for q in file_qs if not q.confirmed
        ]
        file_dtos.append(
            ExamFile(
                id=fm.id,
                name=fm.name,
                year=fm.year,
                meta=fm.meta,
                status=fm.status,  # type: ignore[arg-type]
                error_reason=fm.error_reason,
                review_questions=unconfirmed if (fm.status == "needs_review" or unconfirmed) else None,
            )
        )

    years = sorted({fm.year for fm in file_models})

    topic_models = session.exec(
        select(TopicStatModel)
        .where(TopicStatModel.workspace_id == ws_model.id)
        .order_by(TopicStatModel.sort_order.asc())
    ).all()
    topic_dtos: list[TopicRow] = []
    for tm in topic_models:
        counts_int = {int(k): int(v) for k, v in (tm.counts_by_year or {}).items()}
        slices_dto: Optional[list[TopicSlice]] = None
        if tm.slices_data:
            slices_dto = [
                TopicSlice(
                    exam_type=s["examType"],
                    lecturer=s["lecturer"],
                    counts={int(yk): int(yv) for yk, yv in s.get("counts", {}).items()},
                )
                for s in tm.slices_data
            ]
        topic_dtos.append(
            TopicRow(
                topic=tm.topic,
                appears_every_year=tm.appears_every_year,
                counts=counts_int,
                slices=slices_dto,
            )
        )

    dossier_models = session.exec(
        select(LecturerDossierModel)
        .where(LecturerDossierModel.workspace_id == ws_model.id)
        .order_by(LecturerDossierModel.sort_order.asc())
    ).all()
    dossier_dtos = [
        LecturerDossier(
            lecturer=dm.lecturer,
            years_detected_label=dm.years_detected_label,
            avg_word_count=dm.avg_word_count,
            question_types=[
                QuestionTypeBreakdown(type=qt["type"], percentage=qt["percentage"])
                for qt in (dm.question_types or [])
            ],
            top_topics=list(dm.top_topics or []),
            signature_topics=list(dm.signature_topics or []),
        )
        for dm in dossier_models
    ]

    pred_models = session.exec(
        select(PredictedQuestionModel)
        .where(PredictedQuestionModel.workspace_id == ws_model.id)
        .order_by(PredictedQuestionModel.rank.asc())
    ).all()
    pred_dtos = [
        PredictedQuestion(
            rank=pm.rank,
            question=pm.question,
            topic=pm.topic,
            frequency_label=pm.frequency_label,
        )
        for pm in pred_models
    ]

    latest_set = session.exec(
        select(PracticeSetModel)
        .where(PracticeSetModel.workspace_id == ws_model.id)
        .order_by(PracticeSetModel.created_at.desc())
    ).first()
    if latest_set is not None:
        practice_items = session.exec(
            select(PracticeItemModel)
            .where(PracticeItemModel.practice_set_id == latest_set.id)
            .order_by(PracticeItemModel.sort_order.asc())
        ).all()
    else:
        practice_items = session.exec(
            select(PracticeItemModel)
            .where(PracticeItemModel.workspace_id == ws_model.id)
            .order_by(PracticeItemModel.sort_order.asc())
        ).all()
    practice_dtos = [
        PracticeQuestion(
            id=pi.id,
            number_label=pi.number_label,
            prompt=pi.prompt,
            topic=pi.topic,
            figure_label=pi.figure_label,
            table=safe_practice_table(pi.table_data),
            choices=safe_practice_choices(pi.choices_data),
            model_answer=pi.model_answer,
            rating=pi.rating,  # type: ignore[arg-type]
        )
        for pi in practice_items
    ]

    ready_count = sum(1 for f in file_dtos if f.status == "done")
    needs_review_count = sum(1 for f in file_dtos if f.status == "needs_review")
    failed_count = sum(1 for f in file_dtos if f.status == "failed")

    q_count = (
        ws_model.question_count_override
        if ws_model.question_count_override is not None
        else len(all_questions)
    )

    return Workspace(
        id=ws_model.id,
        name=ws_model.name,
        question_count=q_count,
        last_activity=ws_model.last_activity_label,
        file_count=len(file_dtos),
        ready=ready_count,
        needs_review=needs_review_count,
        failed=failed_count,
        context=context_dto,
        files=file_dtos,
        years=years,
        topic_map=topic_dtos,
        dossiers=dossier_dtos,
        predictions=pred_dtos,
        prediction_total=ws_model.prediction_total,
        practice_set=practice_dtos,
    )


def list_workspaces_service(session: Session, user_id: str) -> list[Workspace]:
    ws_models = session.exec(
        select(WorkspaceModel)
        .where(owned_by(user_id))
        .order_by(WorkspaceModel.last_activity_at.desc())
    ).all()
    return [hydrate_workspace(session, w) for w in ws_models]


def get_workspace_service(session: Session, workspace_id: str) -> Optional[Workspace]:
    ws_model = session.get(WorkspaceModel, workspace_id)
    if ws_model is None:
        return None
    return hydrate_workspace(session, ws_model)


def create_workspace_service(
    session: Session, body: CreateWorkspaceRequest, user_id: str
) -> Workspace:
    raw_name = (body.name or "").strip()
    if not raw_name or raw_name.lower() == "untitled":
        inferred = infer_course_name_from_filenames(body.file_names)
        final_name = inferred
    else:
        final_name = raw_name

    ws_id = slugify_workspace_id(final_name)
    now = datetime.now(timezone.utc)
    year = now.year

    ws_model = WorkspaceModel(
        id=ws_id,
        user_id=user_id,
        name=final_name,
        question_count_override=None,
        last_activity_at=now,
        last_activity_label="Just now",
    )
    session.add(ws_model)
    session.flush()
    session.add(
        ExamContextModel(
            workspace_id=ws_id,
            exam_type="Final",
            lecturer="",
            exam_date="",
            days_left=0,
        )
    )

    for idx, fname in enumerate(body.file_names):
        session.add(
            SourceFileModel(
                id=f"{ws_id}-f{idx + 1}",
                workspace_id=ws_id,
                name=fname,
                year=year,
                exam_type="Final",
                lecturer="",
                meta="Uploaded just now",
                status="done",
            )
        )

    session.commit()
    session.refresh(ws_model)
    return hydrate_workspace(session, ws_model)


def update_workspace_service(
    session: Session, workspace_id: str, body: UpdateWorkspaceRequest
) -> Optional[Workspace]:
    ws_model = session.get(WorkspaceModel, workspace_id)
    if ws_model is None:
        return None
    if body.name is not None and body.name.strip():
        ws_model.name = body.name.strip()
    if body.context is not None:
        ctx_model = session.exec(
            select(ExamContextModel).where(ExamContextModel.workspace_id == workspace_id)
        ).first()
        if ctx_model is None:
            ctx_model = ExamContextModel(workspace_id=workspace_id)
            session.add(ctx_model)
        ctx_model.exam_type = body.context.exam_type
        ctx_model.lecturer = body.context.lecturer
        ctx_model.exam_date = body.context.date
        ctx_model.days_left = body.context.days_left
        ctx_model.syllabus = body.context.syllabus
        ctx_model.updated_at = datetime.now(timezone.utc)

    ws_model.last_activity_at = datetime.now(timezone.utc)
    ws_model.last_activity_label = "Just now"
    session.add(ws_model)
    session.commit()
    session.refresh(ws_model)
    return hydrate_workspace(session, ws_model)


def delete_workspace_service(session: Session, workspace_id: str) -> bool:
    ws_model = session.get(WorkspaceModel, workspace_id)
    if ws_model is None:
        return False

    q_ids = [
        q.id
        for q in session.exec(
            select(QuestionModel).where(QuestionModel.workspace_id == workspace_id)
        ).all()
    ]
    if q_ids:
        session.exec(
            delete(QuestionTagModel).where(QuestionTagModel.question_id.in_(q_ids))  # type: ignore[attr-defined]
        )
    session.exec(delete(QuestionModel).where(QuestionModel.workspace_id == workspace_id))
    session.exec(delete(SourceFileModel).where(SourceFileModel.workspace_id == workspace_id))
    session.exec(delete(ExamContextModel).where(ExamContextModel.workspace_id == workspace_id))
    session.exec(delete(TopicStatModel).where(TopicStatModel.workspace_id == workspace_id))
    session.exec(delete(LecturerDossierModel).where(LecturerDossierModel.workspace_id == workspace_id))
    session.exec(delete(PredictedQuestionModel).where(PredictedQuestionModel.workspace_id == workspace_id))
    session.exec(delete(PracticeItemModel).where(PracticeItemModel.workspace_id == workspace_id))
    session.exec(delete(PracticeSetModel).where(PracticeSetModel.workspace_id == workspace_id))
    session.exec(delete(ProcessingJobModel).where(ProcessingJobModel.workspace_id == workspace_id))
    session.delete(ws_model)
    session.commit()
    return True


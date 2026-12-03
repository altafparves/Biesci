from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Session, select
from app.infrastructure.ai import MultiProviderAiAdapter, get_ai_adapter
from app.infrastructure.db.models import (
    QuestionModel,
    QuestionTagModel,
    SourceFileModel,
    TopicStatModel,
    WorkspaceModel,
)
from app.schemas.domain import ExtractedQuestion
from app.schemas.questions import PatchQuestionRequest, PatchQuestionTagsRequest
from app.services.workspace_service import hydrate_question_dto
from app.worker.hub import processing_hub

CONFIDENCE_THRESHOLD = 75
TAG_KEYS = ("course", "topic", "year", "lecturer", "type")
TAG_LABELS: dict[str, str] = {
    "course": "Course",
    "topic": "Topic",
    "year": "Year",
    "lecturer": "Lecturer",
    "type": "Type",
}


def _question_needs_review(question: QuestionModel, tag_rows: list[QuestionTagModel]) -> bool:
    return (not question.confirmed) or any(t.low_confidence for t in tag_rows)


def _touch_workspace_activity(session: Session, workspace_id: str) -> None:
    ws = session.get(WorkspaceModel, workspace_id)
    if ws is None:
        return
    ws.last_activity_at = datetime.now(timezone.utc)
    ws.last_activity_label = "Just now"
    session.add(ws)


def _reconcile_source_review_status(session: Session, source: SourceFileModel) -> bool:
    """Transitions a needs_review source file to done once every question on it is confirmed."""
    if source.status != "needs_review":
        return False

    questions = session.exec(
        select(QuestionModel).where(QuestionModel.source_file_id == source.id)
    ).all()
    for q in questions:
        tags = session.exec(
            select(QuestionTagModel).where(QuestionTagModel.question_id == q.id)
        ).all()
        if _question_needs_review(q, tags):
            return False

    source.status = "done"
    session.add(source)
    return True


async def _trigger_insight_refresh(session: Session, workspace_id: str) -> None:
    """Recomputes workspace insights when InsightService is available and emits InsightsUpdated."""
    try:
        from app.services.insight_service import InsightService  # type: ignore[import-not-found]

        InsightService(session).recompute_all(workspace_id)
    except ImportError:
        pass

    await processing_hub.publish(
        "InsightsUpdated",
        workspace_id,
        {"updatedTypes": ["topic-map", "lecturer-dossier", "exam-prediction"]},
    )


async def classify_and_persist_question_tags(
    session: Session,
    *,
    workspace: WorkspaceModel,
    source: SourceFileModel,
    question: QuestionModel,
    known_topics: Optional[list[str]] = None,
    ai_adapter: Optional[MultiProviderAiAdapter] = None,
) -> ExtractedQuestion:
    """Classifies 5 tags for a question, embeds its text, and enforces the <75% low-confidence gate."""
    adapter = ai_adapter or get_ai_adapter()

    topics_list = list(known_topics) if known_topics is not None else [
        t.topic
        for t in session.exec(
            select(TopicStatModel).where(TopicStatModel.workspace_id == workspace.id)
        ).all()
    ]

    tag_set = await adapter.classify_question_tags(
        question_text=question.text,
        course_name=workspace.name,
        filename_meta={
            "year": source.year,
            "lecturer": source.lecturer,
            "examType": source.exam_type,
        },
        known_topics=topics_list,
    )

    if question.embedding is None:
        question.embedding = await adapter.embed_query(question.text)

    existing_rows = {
        row.tag_key: row
        for row in session.exec(
            select(QuestionTagModel).where(QuestionTagModel.question_id == question.id)
        ).all()
    }

    classified_by_key = {
        "course": tag_set.course,
        "topic": tag_set.topic,
        "year": tag_set.year,
        "lecturer": tag_set.lecturer,
        "type": tag_set.type,
    }

    low_confidence_labels: list[str] = []
    for key in TAG_KEYS:
        classified = classified_by_key[key]
        is_low = classified.confidence < CONFIDENCE_THRESHOLD
        if is_low:
            low_confidence_labels.append(TAG_LABELS[key])

        row = existing_rows.get(key)
        if row is None:
            row = QuestionTagModel(
                question_id=question.id,
                tag_key=key,
                label=TAG_LABELS[key],
                value=classified.value,
                confidence=classified.confidence,
                low_confidence=is_low,
                confirmed=not is_low,
            )
        else:
            row.label = TAG_LABELS[key]
            row.value = classified.value
            row.confidence = classified.confidence
            row.low_confidence = is_low
            row.confirmed = not is_low
        session.add(row)

    has_low = len(low_confidence_labels) > 0
    question.confirmed = not has_low
    session.add(question)

    status_changed = False
    if has_low:
        if source.status != "needs_review":
            source.status = "needs_review"
            session.add(source)
            status_changed = True
    else:
        status_changed = _reconcile_source_review_status(session, source)

    _touch_workspace_activity(session, workspace.id)
    session.commit()
    session.refresh(question)
    session.refresh(source)

    if has_low:
        await processing_hub.publish(
            "TagsNeedReview",
            workspace.id,
            {
                "sourceId": source.id,
                "questionId": question.id,
                "lowConfidenceTags": low_confidence_labels,
            },
        )
    if status_changed:
        await processing_hub.publish(
            "SourceStatusChanged",
            workspace.id,
            {
                "sourceId": source.id,
                "status": source.status,
                "errorReason": source.error_reason,
            },
        )

    return hydrate_question_dto(session, question)


def list_questions_service(
    session: Session,
    workspace_id: str,
    *,
    topic: Optional[str] = None,
    year: Optional[str] = None,
    lecturer: Optional[str] = None,
    question_type: Optional[str] = None,
    needs_review: Optional[bool] = None,
    source_id: Optional[str] = None,
) -> list[ExtractedQuestion]:
    stmt = (
        select(QuestionModel)
        .where(QuestionModel.workspace_id == workspace_id)
        .order_by(QuestionModel.question_number.asc(), QuestionModel.id.asc())
    )
    if source_id:
        stmt = stmt.where(QuestionModel.source_file_id == source_id)

    questions = session.exec(stmt).all()
    if not questions:
        return []

    q_ids = [q.id for q in questions]
    all_tags = session.exec(
        select(QuestionTagModel).where(QuestionTagModel.question_id.in_(q_ids))  # type: ignore[attr-defined]
    ).all()
    tags_by_q: dict[str, list[QuestionTagModel]] = {}
    for t in all_tags:
        tags_by_q.setdefault(t.question_id, []).append(t)

    filters = {
        "topic": topic.strip().lower() if topic else None,
        "year": year.strip().lower() if year else None,
        "lecturer": lecturer.strip().lower() if lecturer else None,
        "type": question_type.strip().lower() if question_type else None,
    }

    results: list[ExtractedQuestion] = []
    for q in questions:
        q_tags = tags_by_q.get(q.id, [])
        if needs_review is not None:
            is_review = _question_needs_review(q, q_tags)
            if is_review != needs_review:
                continue

        by_key = {t.tag_key: t.value.strip().lower() for t in q_tags}
        matched = True
        for f_key, f_val in filters.items():
            if f_val is not None and by_key.get(f_key, "") != f_val:
                matched = False
                break
        if not matched:
            continue

        results.append(hydrate_question_dto(session, q))
    return results


def get_question_service(
    session: Session, workspace_id: str, question_id: str
) -> Optional[ExtractedQuestion]:
    q = session.get(QuestionModel, question_id)
    if q is None or q.workspace_id != workspace_id:
        return None
    return hydrate_question_dto(session, q)


def patch_question_service(
    session: Session,
    workspace_id: str,
    question_id: str,
    body: PatchQuestionRequest,
) -> Optional[ExtractedQuestion]:
    q = session.get(QuestionModel, question_id)
    if q is None or q.workspace_id != workspace_id:
        return None

    if body.text is not None:
        q.text = body.text
    if body.number_label is not None:
        q.number_label = body.number_label

    session.add(q)
    _touch_workspace_activity(session, workspace_id)
    session.commit()
    session.refresh(q)
    return hydrate_question_dto(session, q)


async def patch_question_tags_service(
    session: Session,
    workspace_id: str,
    question_id: str,
    body: PatchQuestionTagsRequest,
) -> Optional[ExtractedQuestion]:
    q = session.get(QuestionModel, question_id)
    if q is None or q.workspace_id != workspace_id:
        return None

    updates = {
        "course": body.course,
        "topic": body.topic,
        "year": body.year,
        "lecturer": body.lecturer,
        "type": body.type,
    }

    existing_rows = {
        row.tag_key: row
        for row in session.exec(
            select(QuestionTagModel).where(QuestionTagModel.question_id == q.id)
        ).all()
    }

    for key, new_val in updates.items():
        if new_val is None:
            continue
        row = existing_rows.get(key)
        if row is None:
            row = QuestionTagModel(
                question_id=q.id,
                tag_key=key,
                label=TAG_LABELS[key],
                value=new_val,
                confidence=100,
                low_confidence=False,
                confirmed=True,
            )
            existing_rows[key] = row
        else:
            row.value = new_val
            row.confidence = 100
            row.low_confidence = False
            row.confirmed = True
        session.add(row)

    # Question becomes confirmed once no low-confidence tags remain on it
    all_tags = list(existing_rows.values())
    if all_tags and all(not t.low_confidence for t in all_tags):
        for t in all_tags:
            t.confirmed = True
            session.add(t)
        q.confirmed = True
        session.add(q)

    session.flush()

    source = session.get(SourceFileModel, q.source_file_id)
    transitioned = False
    if source is not None:
        transitioned = _reconcile_source_review_status(session, source)

    _touch_workspace_activity(session, workspace_id)
    session.commit()
    session.refresh(q)

    if transitioned and source is not None:
        await processing_hub.publish(
            "SourceStatusChanged",
            workspace_id,
            {
                "sourceId": source.id,
                "status": source.status,
                "errorReason": source.error_reason,
            },
        )
        await _trigger_insight_refresh(session, workspace_id)

    return hydrate_question_dto(session, q)


async def confirm_question_tags_service(
    session: Session,
    workspace_id: str,
    question_id: str,
) -> Optional[ExtractedQuestion]:
    q = session.get(QuestionModel, question_id)
    if q is None or q.workspace_id != workspace_id:
        return None

    tag_rows = session.exec(
        select(QuestionTagModel).where(QuestionTagModel.question_id == q.id)
    ).all()
    for row in tag_rows:
        row.low_confidence = False
        row.confirmed = True
        session.add(row)

    q.confirmed = True
    session.add(q)
    session.flush()

    source = session.get(SourceFileModel, q.source_file_id)
    transitioned = False
    if source is not None:
        transitioned = _reconcile_source_review_status(session, source)

    _touch_workspace_activity(session, workspace_id)
    session.commit()
    session.refresh(q)

    if transitioned and source is not None:
        await processing_hub.publish(
            "SourceStatusChanged",
            workspace_id,
            {
                "sourceId": source.id,
                "status": source.status,
                "errorReason": source.error_reason,
            },
        )
        await _trigger_insight_refresh(session, workspace_id)

    return hydrate_question_dto(session, q)


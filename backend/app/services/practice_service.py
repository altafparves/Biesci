from datetime import datetime, timezone
from typing import Any, Optional
import uuid
from sqlmodel import Session, select
from app.infrastructure.ai import (
    GeneratedPracticeDraft,
    HeuristicAiEngine,
    MultiProviderAiAdapter,
    get_ai_adapter,
)
from app.infrastructure.db.models import (
    ExamContextModel,
    LecturerDossierModel,
    PracticeItemModel,
    PracticeSetModel,
    PredictedQuestionModel,
    QuestionModel,
    WorkspaceModel,
)
from app.schemas.domain import (
    PracticeChoice,
    PracticeQuestion,
    PracticeTable,
    SelfReportRating,
)
from app.schemas.practice import (
    GeneratePracticeSetRequest,
    PracticeAnswerResponse,
    PracticeSetResponse,
    UpdatePracticeRatingResponse,
)
from app.worker.hub import processing_hub


def _to_practice_question(pi: PracticeItemModel) -> PracticeQuestion:
    return PracticeQuestion(
        id=pi.id,
        number_label=pi.number_label,
        prompt=pi.prompt,
        topic=pi.topic,
        figure_label=pi.figure_label,
        table=PracticeTable(**pi.table_data) if pi.table_data else None,
        choices=[PracticeChoice(**c) for c in pi.choices_data] if pi.choices_data else None,
        model_answer=pi.model_answer,
        rating=pi.rating,  # type: ignore[arg-type]
    )


def _to_practice_set_response(
    ps: PracticeSetModel, items: list[PracticeItemModel]
) -> PracticeSetResponse:
    return PracticeSetResponse(
        id=ps.id,
        workspace_id=ps.workspace_id,
        title=ps.title,
        target_topics=list(ps.target_topics or []),
        count=len(items),
        created_at=ps.created_at,
        items=[_to_practice_question(pi) for pi in items],
    )


def _average_dossier(dossiers: list[LecturerDossierModel]) -> Optional[dict[str, Any]]:
    if not dossiers:
        return None
    avg_words = round(sum(d.avg_word_count for d in dossiers) / len(dossiers))
    type_sums: dict[str, list[int]] = {}
    top_topics: list[str] = []
    seen_topics: set[str] = set()
    for d in dossiers:
        for qt in d.question_types or []:
            type_sums.setdefault(qt["type"], []).append(int(qt["percentage"]))
        for t in d.top_topics or []:
            if t.lower() not in seen_topics:
                seen_topics.add(t.lower())
                top_topics.append(t)
    avg_types = [
        {"type": k, "percentage": round(sum(vals) / len(vals))}
        for k, vals in type_sums.items()
    ]
    return {
        "lecturer": "Workspace Average",
        "avgWordCount": avg_words,
        "questionTypes": avg_types,
        "topTopics": top_topics[:4],
    }


def resolve_generation_profile(
    session: Session,
    workspace_id: str,
    requested_topics: list[str],
) -> tuple[Optional[dict[str, Any]], list[str], list[str]]:
    """Resolve active lecturer dossier, target topics, and corpus question exemplars."""
    ws = session.get(WorkspaceModel, workspace_id)
    ctx = session.exec(
        select(ExamContextModel).where(ExamContextModel.workspace_id == workspace_id)
    ).first()
    dossiers = list(
        session.exec(
            select(LecturerDossierModel)
            .where(LecturerDossierModel.workspace_id == workspace_id)
            .order_by(LecturerDossierModel.sort_order.asc())
        ).all()
    )

    dossier_dict: Optional[dict[str, Any]] = None
    target_lec = (ctx.lecturer if ctx else "").strip().lower()
    if target_lec:
        matched = next(
            (d for d in dossiers if d.lecturer.strip().lower() == target_lec),
            None,
        )
        if matched is not None:
            dossier_dict = {
                "lecturer": matched.lecturer,
                "avgWordCount": matched.avg_word_count,
                "questionTypes": list(matched.question_types or []),
                "topTopics": list(matched.top_topics or []),
                "signatureTopics": list(matched.signature_topics or []),
            }
    if dossier_dict is None:
        dossier_dict = _average_dossier(dossiers)

    cleaned_requested = [t.strip() for t in requested_topics if t and t.strip()]
    if cleaned_requested:
        target_topics = cleaned_requested
    else:
        preds = session.exec(
            select(PredictedQuestionModel)
            .where(PredictedQuestionModel.workspace_id == workspace_id)
            .order_by(PredictedQuestionModel.rank.asc())
        ).all()
        merged: list[str] = []
        seen: set[str] = set()
        for p in preds:
            if p.topic.lower() not in seen:
                seen.add(p.topic.lower())
                merged.append(p.topic)
        for t in (dossier_dict or {}).get("topTopics", []):
            if str(t).lower() not in seen:
                seen.add(str(t).lower())
                merged.append(str(t))
        target_topics = merged or ([ws.name] if ws else ["General"])

    corpus_rows = session.exec(
        select(QuestionModel.text)
        .where(QuestionModel.workspace_id == workspace_id)
        .order_by(QuestionModel.question_number.asc())
        .limit(15)
    ).all()
    corpus_questions = [str(text) for text in corpus_rows if text]
    return dossier_dict, target_topics, corpus_questions


async def generate_practice_set_service(
    session: Session,
    workspace_id: str,
    body: GeneratePracticeSetRequest,
    *,
    ai_adapter: Optional[MultiProviderAiAdapter] = None,
) -> Optional[PracticeSetResponse]:
    ws = session.get(WorkspaceModel, workspace_id)
    if ws is None:
        return None

    dossier_dict, target_topics, corpus_questions = resolve_generation_profile(
        session, workspace_id, body.topics
    )
    adapter = ai_adapter or get_ai_adapter()

    drafts: list[GeneratedPracticeDraft] = await adapter.generate_practice_questions(
        course_name=ws.name,
        dossier=dossier_dict,
        topics=target_topics,
        count=body.count,
        corpus_questions=corpus_questions,
    )

    # Guarantee exact requested count
    if len(drafts) > body.count:
        drafts = drafts[: body.count]
    elif len(drafts) < body.count:
        needed = body.count - len(drafts)
        top_up = await HeuristicAiEngine().generate_practice_questions(
            course_name=ws.name,
            dossier=dossier_dict,
            topics=target_topics,
            count=needed,
            corpus_questions=corpus_questions,
        )
        drafts.extend(top_up[:needed])

    now = datetime.now(timezone.utc)
    ps = PracticeSetModel(
        id=f"ps-{uuid.uuid4().hex[:10]}",
        workspace_id=workspace_id,
        title=f"{ws.name} Practice Set",
        target_topics=target_topics,
        created_at=now,
    )
    session.add(ps)
    session.flush()

    persisted_items: list[PracticeItemModel] = []
    for idx, draft in enumerate(drafts, start=1):
        item = PracticeItemModel(
            id=f"pi-{uuid.uuid4().hex[:10]}",
            practice_set_id=ps.id,
            workspace_id=workspace_id,
            sort_order=idx - 1,
            number_label=f"Q{idx}",
            prompt=draft.prompt,
            topic=draft.topic if draft.topic in target_topics else target_topics[(idx - 1) % len(target_topics)],
            figure_label=draft.figure_label,
            table_data=draft.table,
            choices_data=draft.choices,
            model_answer=draft.model_answer,
            rating="unrated",
        )
        session.add(item)
        persisted_items.append(item)

    ws.last_activity_at = now
    ws.last_activity_label = "Just now"
    session.add(ws)
    session.commit()
    session.refresh(ps)

    await processing_hub.publish(
        "InsightsUpdated",
        workspace_id,
        {"updatedTypes": ["practice-set"], "practiceSetId": ps.id},
    )
    return _to_practice_set_response(ps, persisted_items)


def list_practice_sets_service(
    session: Session, workspace_id: str
) -> list[PracticeSetResponse]:
    sets = session.exec(
        select(PracticeSetModel)
        .where(PracticeSetModel.workspace_id == workspace_id)
        .order_by(PracticeSetModel.created_at.desc())
    ).all()
    responses: list[PracticeSetResponse] = []
    for ps in sets:
        items = list(
            session.exec(
                select(PracticeItemModel)
                .where(PracticeItemModel.practice_set_id == ps.id)
                .order_by(PracticeItemModel.sort_order.asc())
            ).all()
        )
        responses.append(_to_practice_set_response(ps, items))
    return responses


def get_practice_set_service(
    session: Session, workspace_id: str, practice_set_id: str
) -> Optional[PracticeSetResponse]:
    ps = session.exec(
        select(PracticeSetModel).where(
            PracticeSetModel.id == practice_set_id,
            PracticeSetModel.workspace_id == workspace_id,
        )
    ).first()
    if ps is None:
        return None
    items = list(
        session.exec(
            select(PracticeItemModel)
            .where(PracticeItemModel.practice_set_id == ps.id)
            .order_by(PracticeItemModel.sort_order.asc())
        ).all()
    )
    return _to_practice_set_response(ps, items)


def get_practice_item_answer_service(
    session: Session, workspace_id: str, item_id: str
) -> Optional[PracticeAnswerResponse]:
    item = session.exec(
        select(PracticeItemModel).where(
            PracticeItemModel.id == item_id,
            PracticeItemModel.workspace_id == workspace_id,
        )
    ).first()
    if item is None:
        return None

    correct_choice_id: Optional[str] = None
    for choice in item.choices_data or []:
        if choice.get("isCorrect") or choice.get("is_correct"):
            correct_choice_id = str(choice.get("id"))
            break

    return PracticeAnswerResponse(
        id=item.id,
        number_label=item.number_label,
        model_answer=item.model_answer,
        correct_choice_id=correct_choice_id,
    )


def update_practice_item_rating_service(
    session: Session,
    workspace_id: str,
    item_id: str,
    rating: SelfReportRating,
) -> Optional[UpdatePracticeRatingResponse]:
    item = session.exec(
        select(PracticeItemModel).where(
            PracticeItemModel.id == item_id,
            PracticeItemModel.workspace_id == workspace_id,
        )
    ).first()
    if item is None:
        return None

    item.rating = rating
    session.add(item)
    session.commit()
    session.refresh(item)

    set_items = session.exec(
        select(PracticeItemModel).where(
            PracticeItemModel.practice_set_id == item.practice_set_id
        )
    ).all()
    rated_count = sum(1 for si in set_items if si.rating != "unrated")
    return UpdatePracticeRatingResponse(
        item=_to_practice_question(item),
        rated_count=rated_count,
        total_count=len(set_items),
    )

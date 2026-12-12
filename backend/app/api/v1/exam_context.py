from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import require_workspace_access
from sqlmodel import Session, select
from app.infrastructure.db.models import ExamContextModel, WorkspaceModel
from app.infrastructure.db.session import get_session
from app.schemas.domain import ExamContext
from app.schemas.insights import UpsertExamContextRequest
from app.services.insight_service import InsightService, compute_days_left
from app.worker.hub import processing_hub

router = APIRouter(
    prefix="/workspaces/{workspace_id}/exam-context",
    tags=["exam-context"],
    dependencies=[Depends(require_workspace_access)],
)


def _require_workspace(session: Session, workspace_id: str) -> WorkspaceModel:
    ws = session.get(WorkspaceModel, workspace_id)
    if ws is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return ws


def _to_exam_context_dto(ctx: ExamContextModel) -> ExamContext:
    return ExamContext(
        exam_type=ctx.exam_type,
        lecturer=ctx.lecturer,
        date=ctx.exam_date,
        days_left=ctx.days_left,
        syllabus=ctx.syllabus,
    )


def _get_or_create_context(session: Session, workspace_id: str) -> ExamContextModel:
    ctx = session.exec(
        select(ExamContextModel).where(ExamContextModel.workspace_id == workspace_id)
    ).first()
    if ctx is None:
        ctx = ExamContextModel(workspace_id=workspace_id)
        session.add(ctx)
        session.commit()
        session.refresh(ctx)
    return ctx


@router.get(
    "",
    response_model=ExamContext,
    summary="Get workspace exam context",
    responses={404: {"description": "Workspace not found."}},
)
def get_exam_context(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> ExamContext:
    """Return the upcoming exam context (exam type, lecturer, date, days left, syllabus)."""
    _require_workspace(session, workspace_id)
    ctx = _get_or_create_context(session, workspace_id)
    return _to_exam_context_dto(ctx)


@router.put(
    "",
    response_model=ExamContext,
    summary="Upsert workspace exam context",
    responses={404: {"description": "Workspace not found."}},
)
async def upsert_exam_context(
    workspace_id: str,
    body: UpsertExamContextRequest,
    session: Session = Depends(get_session),
) -> ExamContext:
    """Create or update exam context and recompute Topic Map & Exam Predictions."""
    _require_workspace(session, workspace_id)
    ctx = _get_or_create_context(session, workspace_id)
    ctx.exam_type = body.exam_type
    ctx.lecturer = body.lecturer
    ctx.exam_date = body.date
    ctx.days_left = compute_days_left(body.date)
    ctx.syllabus = body.syllabus
    ctx.updated_at = datetime.now(timezone.utc)
    session.add(ctx)
    session.commit()
    session.refresh(ctx)

    svc = InsightService(session)
    svc.recompute_topic_map(workspace_id)
    preds = svc.recompute_predictions(workspace_id)

    await processing_hub.publish(
        "InsightsUpdated",
        workspace_id,
        {"type": "exam-prediction", "updatedCount": len(preds)},
    )
    return _to_exam_context_dto(ctx)


@router.delete(
    "",
    response_model=ExamContext,
    summary="Reset workspace exam context",
    responses={404: {"description": "Workspace not found."}},
)
async def delete_exam_context(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> ExamContext:
    """Reset exam context fields to defaults and recompute Exam Predictions."""
    _require_workspace(session, workspace_id)
    ctx = _get_or_create_context(session, workspace_id)
    ctx.exam_type = "Final"
    ctx.lecturer = ""
    ctx.exam_date = ""
    ctx.days_left = 0
    ctx.syllabus = None
    ctx.updated_at = datetime.now(timezone.utc)
    session.add(ctx)
    session.commit()
    session.refresh(ctx)

    preds = InsightService(session).recompute_predictions(workspace_id)
    await processing_hub.publish(
        "InsightsUpdated",
        workspace_id,
        {"type": "exam-prediction", "updatedCount": len(preds)},
    )
    return _to_exam_context_dto(ctx)

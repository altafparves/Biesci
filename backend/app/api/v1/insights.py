from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.api.deps import require_workspace_access
from sqlmodel import Session, select
from app.infrastructure.db.models import ExamContextModel, WorkspaceModel
from app.infrastructure.db.session import get_session
from app.schemas.domain import ExamContext, LecturerDossier
from app.schemas.insights import (
    PredictionsResponse,
    RegenerateInsightResponse,
    TopicMapResponse,
)
from app.services.insight_service import InsightService
from app.worker.hub import processing_hub

router = APIRouter(
    prefix="/workspaces/{workspace_id}/insights",
    tags=["insights"],
    dependencies=[Depends(require_workspace_access)],
)

VALID_INSIGHT_TYPES = ("topic-map", "lecturer-dossier", "exam-prediction")


def _require_workspace(session: Session, workspace_id: str) -> WorkspaceModel:
    ws = session.get(WorkspaceModel, workspace_id)
    if ws is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return ws


@router.get("/topic-map", response_model=TopicMapResponse)
def get_topic_map(
    workspace_id: str,
    exam_type: Optional[str] = Query(default=None, alias="examType"),
    lecturer: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> TopicMapResponse:
    _require_workspace(session, workspace_id)
    svc = InsightService(session)
    years = svc.get_years(workspace_id)
    rows = svc.get_topic_map(workspace_id, exam_type=exam_type, lecturer=lecturer)
    return TopicMapResponse(years=years, rows=rows)


@router.get("/lecturers", response_model=list[LecturerDossier])
def list_lecturers(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> list[LecturerDossier]:
    _require_workspace(session, workspace_id)
    return InsightService(session).list_lecturers(workspace_id)


@router.get("/lecturers/{name}/dossier", response_model=LecturerDossier)
def get_lecturer_dossier(
    workspace_id: str,
    name: str,
    session: Session = Depends(get_session),
) -> LecturerDossier:
    _require_workspace(session, workspace_id)
    dossier = InsightService(session).get_lecturer_dossier(workspace_id, name)
    if dossier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lecturer dossier '{name}' not found in workspace '{workspace_id}'",
        )
    return dossier


@router.get("/predictions", response_model=PredictionsResponse)
def get_predictions(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> PredictionsResponse:
    _require_workspace(session, workspace_id)
    ctx_model = session.exec(
        select(ExamContextModel).where(ExamContextModel.workspace_id == workspace_id)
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
    predictions, total = InsightService(session).get_predictions(workspace_id)
    return PredictionsResponse(
        context=context_dto,
        prediction_total=total,
        predictions=predictions,
    )


@router.post("/{insight_type}/regenerate", response_model=RegenerateInsightResponse)
async def regenerate_insight(
    workspace_id: str,
    insight_type: str,
    session: Session = Depends(get_session),
) -> RegenerateInsightResponse:
    _require_workspace(session, workspace_id)
    if insight_type not in VALID_INSIGHT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid insight type '{insight_type}'. Valid types: {', '.join(VALID_INSIGHT_TYPES)}",
        )

    svc = InsightService(session)
    if insight_type == "topic-map":
        updated_count = len(svc.recompute_topic_map(workspace_id))
    elif insight_type == "lecturer-dossier":
        updated_count = len(svc.recompute_lecturer_dossiers(workspace_id))
    else:
        updated_count = len(svc.recompute_predictions(workspace_id))

    await processing_hub.publish(
        "InsightsUpdated",
        workspace_id,
        {"type": insight_type, "updatedCount": updated_count},
    )
    return RegenerateInsightResponse(
        type=insight_type,
        updated_count=updated_count,
        workspace_id=workspace_id,
    )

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
from app.infrastructure.db.models import UserModel
from app.services.auth_service import get_optional_user
from app.services.insight_service import InsightService
from app.services.plans import (
    check_prediction_generate,
    limits_for,
    record_prediction_generated,
    require_lecturer_dossier,
    require_prediction_access,
)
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


@router.get(
    "/topic-map",
    response_model=TopicMapResponse,
    summary="Get workspace Topic Map",
)
def get_topic_map(
    workspace_id: str,
    exam_type: Optional[str] = Query(default=None, alias="examType"),
    lecturer: Optional[str] = Query(default=None),
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> TopicMapResponse:
    """Return cross-year topic frequency heatmap (filtered by plan year limits)."""
    _require_workspace(session, workspace_id)
    svc = InsightService(session)
    years = svc.get_years(workspace_id)
    rows = svc.get_topic_map(workspace_id, exam_type=exam_type, lecturer=lecturer)
    max_years = limits_for(user)["topicMapYears"]
    if max_years is not None:
        # Free plan: only the most recent year(s), not the cross-year view.
        years = sorted(years)[-max_years:]
        rows = [
            row.model_copy(
                update={
                    "counts": {y: c for y, c in row.counts.items() if y in years},
                    "slices": [
                        s.model_copy(update={"counts": {y: c for y, c in s.counts.items() if y in years}})
                        for s in (row.slices or [])
                    ]
                    or None,
                }
            )
            for row in rows
        ]
    return TopicMapResponse(years=years, rows=rows)


@router.get(
    "/lecturers",
    response_model=list[LecturerDossier],
    summary="List lecturer dossiers",
    responses={402: {"description": "Plan does not include Lecturer Dossiers (`upgrade_required`)."}},
)
def list_lecturers(
    workspace_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> list[LecturerDossier]:
    """List testing-style dossiers for all lecturers detected in the workspace."""
    _require_workspace(session, workspace_id)
    require_lecturer_dossier(user)
    return InsightService(session).list_lecturers(workspace_id)


@router.get(
    "/lecturers/{name}/dossier",
    response_model=LecturerDossier,
    summary="Get lecturer dossier by name",
    responses={
        402: {"description": "Plan does not include Lecturer Dossiers (`upgrade_required`)."},
        404: {"description": "Lecturer dossier not found."},
    },
)
def get_lecturer_dossier(
    workspace_id: str,
    name: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> LecturerDossier:
    """Fetch a single lecturer's testing profile and question-type breakdown."""
    _require_workspace(session, workspace_id)
    require_lecturer_dossier(user)
    dossier = InsightService(session).get_lecturer_dossier(workspace_id, name)
    if dossier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lecturer dossier '{name}' not found in workspace '{workspace_id}'",
        )
    return dossier


@router.get(
    "/predictions",
    response_model=PredictionsResponse,
    summary="Get ranked exam predictions",
    responses={402: {"description": "Plan does not include Exam Predictions (`upgrade_required`)."}},
)
def get_predictions(
    workspace_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> PredictionsResponse:
    """Return ranked exam predictions alongside the workspace's exam context."""
    _require_workspace(session, workspace_id)
    require_prediction_access(user)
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


@router.post(
    "/{insight_type}/regenerate",
    response_model=RegenerateInsightResponse,
    summary="Regenerate workspace insights",
    responses={
        400: {"description": "Invalid insight type."},
        402: {"description": "Plan limit reached (`upgrade_required`)."},
    },
)
async def regenerate_insight(
    workspace_id: str,
    insight_type: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> RegenerateInsightResponse:
    """Recompute `topic-map`, `lecturer-dossier`, or `exam-prediction` insights on demand."""
    ws = _require_workspace(session, workspace_id)
    if insight_type not in VALID_INSIGHT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid insight type '{insight_type}'. Valid types: {', '.join(VALID_INSIGHT_TYPES)}",
        )

    if insight_type == "lecturer-dossier":
        require_lecturer_dossier(user)
    elif insight_type == "exam-prediction":
        check_prediction_generate(user, ws)

    svc = InsightService(session)
    if insight_type == "topic-map":
        updated_count = len(svc.recompute_topic_map(workspace_id))
    elif insight_type == "lecturer-dossier":
        updated_count = len(svc.recompute_lecturer_dossiers(workspace_id))
    else:
        updated_count = len(svc.recompute_predictions(workspace_id))
        record_prediction_generated(session, ws)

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

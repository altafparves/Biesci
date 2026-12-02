from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.api.deps import require_workspace_access
from sqlmodel import Session
from app.infrastructure.db.models import WorkspaceModel
from app.infrastructure.db.session import get_session
from app.schemas.domain import ExtractedQuestion
from app.schemas.questions import PatchQuestionRequest, PatchQuestionTagsRequest
from app.services.classification_service import (
    confirm_question_tags_service,
    get_question_service,
    list_questions_service,
    patch_question_service,
    patch_question_tags_service,
)

router = APIRouter(
    prefix="/workspaces/{workspace_id}/questions",
    tags=["questions"],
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


@router.get("", response_model=list[ExtractedQuestion])
def list_questions(
    workspace_id: str,
    topic: Optional[str] = Query(default=None),
    year: Optional[str] = Query(default=None),
    lecturer: Optional[str] = Query(default=None),
    question_type: Optional[str] = Query(default=None, alias="type"),
    needs_review: Optional[bool] = Query(default=None, alias="needsReview"),
    source_id: Optional[str] = Query(default=None, alias="sourceId"),
    session: Session = Depends(get_session),
) -> list[ExtractedQuestion]:
    _require_workspace(session, workspace_id)
    return list_questions_service(
        session,
        workspace_id,
        topic=topic,
        year=year,
        lecturer=lecturer,
        question_type=question_type,
        needs_review=needs_review,
        source_id=source_id,
    )


@router.get("/{question_id}", response_model=ExtractedQuestion)
def get_question(
    workspace_id: str,
    question_id: str,
    session: Session = Depends(get_session),
) -> ExtractedQuestion:
    _require_workspace(session, workspace_id)
    q = get_question_service(session, workspace_id, question_id)
    if q is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question '{question_id}' not found in workspace '{workspace_id}'",
        )
    return q


@router.patch("/{question_id}", response_model=ExtractedQuestion)
def patch_question(
    workspace_id: str,
    question_id: str,
    body: PatchQuestionRequest,
    session: Session = Depends(get_session),
) -> ExtractedQuestion:
    _require_workspace(session, workspace_id)
    q = patch_question_service(session, workspace_id, question_id, body)
    if q is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question '{question_id}' not found in workspace '{workspace_id}'",
        )
    return q


@router.patch("/{question_id}/tags", response_model=ExtractedQuestion)
async def patch_question_tags(
    workspace_id: str,
    question_id: str,
    body: PatchQuestionTagsRequest,
    session: Session = Depends(get_session),
) -> ExtractedQuestion:
    _require_workspace(session, workspace_id)
    q = await patch_question_tags_service(session, workspace_id, question_id, body)
    if q is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question '{question_id}' not found in workspace '{workspace_id}'",
        )
    return q


@router.post("/{question_id}/tags/confirm", response_model=ExtractedQuestion)
async def confirm_question_tags(
    workspace_id: str,
    question_id: str,
    session: Session = Depends(get_session),
) -> ExtractedQuestion:
    _require_workspace(session, workspace_id)
    q = await confirm_question_tags_service(session, workspace_id, question_id)
    if q is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Question '{question_id}' not found in workspace '{workspace_id}'",
        )
    return q

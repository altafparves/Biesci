from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import require_workspace_access
from sqlmodel import Session
from app.infrastructure.db.models import UserModel, WorkspaceModel
from app.services.auth_service import get_optional_user
from app.services.plans import check_practice_generate, record_practice_generated
from app.infrastructure.db.session import get_session
from app.schemas.practice import (
    GeneratePracticeSetRequest,
    PracticeAnswerResponse,
    PracticeSetResponse,
    UpdatePracticeRatingRequest,
    UpdatePracticeRatingResponse,
)
from app.services.practice_service import (
    generate_practice_set_service,
    get_practice_item_answer_service,
    get_practice_set_service,
    list_practice_sets_service,
    update_practice_item_rating_service,
)

router = APIRouter(
    prefix="/workspaces/{workspace_id}/practice-sets",
    tags=["practice-sets"],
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


@router.post(
    "",
    response_model=PracticeSetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a style-matched practice set",
    responses={402: {"description": "Monthly practice set limit reached (`upgrade_required`)."}},
)
async def create_practice_set(
    workspace_id: str,
    body: GeneratePracticeSetRequest,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> PracticeSetResponse:
    """Generate a new practice set tailored to workspace topics and lecturer style."""
    _require_workspace(session, workspace_id)
    check_practice_generate(user)
    result = await generate_practice_set_service(session, workspace_id, body)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    record_practice_generated(session, user)
    return result


@router.get(
    "",
    response_model=list[PracticeSetResponse],
    summary="List practice sets",
)
def list_practice_sets(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> list[PracticeSetResponse]:
    """List all generated practice sets in the workspace."""
    _require_workspace(session, workspace_id)
    return list_practice_sets_service(session, workspace_id)


@router.get(
    "/items/{item_id}/answer",
    response_model=PracticeAnswerResponse,
    summary="Reveal practice item answer",
    responses={404: {"description": "Practice item not found."}},
)
def get_practice_item_answer(
    workspace_id: str,
    item_id: str,
    session: Session = Depends(get_session),
) -> PracticeAnswerResponse:
    """Reveal the solution and explanation for a practice set item."""
    _require_workspace(session, workspace_id)
    ans = get_practice_item_answer_service(session, workspace_id, item_id)
    if ans is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Practice item '{item_id}' not found in workspace '{workspace_id}'",
        )
    return ans


@router.put(
    "/items/{item_id}/rating",
    response_model=UpdatePracticeRatingResponse,
    summary="Submit self-report rating",
    responses={404: {"description": "Practice item not found."}},
)
def update_practice_item_rating(
    workspace_id: str,
    item_id: str,
    body: UpdatePracticeRatingRequest,
    session: Session = Depends(get_session),
) -> UpdatePracticeRatingResponse:
    """Record self-report confidence rating (`understood`, `unsure`, `not_yet`, `unrated`)."""
    _require_workspace(session, workspace_id)
    res = update_practice_item_rating_service(session, workspace_id, item_id, body.rating)
    if res is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Practice item '{item_id}' not found in workspace '{workspace_id}'",
        )
    return res


@router.get(
    "/{practice_set_id}",
    response_model=PracticeSetResponse,
    summary="Get practice set by ID",
    responses={404: {"description": "Practice set not found."}},
)
def get_practice_set(
    workspace_id: str,
    practice_set_id: str,
    session: Session = Depends(get_session),
) -> PracticeSetResponse:
    """Fetch a single practice set and its items."""
    _require_workspace(session, workspace_id)
    ps = get_practice_set_service(session, workspace_id, practice_set_id)
    if ps is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Practice set '{practice_set_id}' not found in workspace '{workspace_id}'",
        )
    return ps

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from app.api.deps import require_workspace_access
from app.infrastructure.db.models import UserModel
from app.infrastructure.db.session import get_session
from app.schemas.domain import (
    CreateWorkspaceRequest,
    UpdateWorkspaceRequest,
    Workspace,
)
from app.services.auth_service import get_optional_user
from app.services.plans import check_workspace_create
from app.services.workspace_service import (
    create_workspace_service,
    delete_workspace_service,
    get_workspace_service,
    list_workspaces_service,
    update_workspace_service,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get(
    "",
    response_model=list[Workspace],
    summary="List workspaces",
)
def list_workspaces(
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> list[Workspace]:
    """List all course workspaces owned by the current (or demo) user."""
    return list_workspaces_service(session, user.id)


@router.post(
    "",
    response_model=Workspace,
    status_code=status.HTTP_201_CREATED,
    summary="Create a workspace",
    responses={402: {"description": "Plan workspace limit reached (`upgrade_required`)."}},
)
def create_workspace(
    body: CreateWorkspaceRequest,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> Workspace:
    """Create a new course workspace, subject to the user's subscription plan limit."""
    check_workspace_create(session, user)
    return create_workspace_service(session, body, user.id)


@router.get(
    "/{workspace_id}",
    response_model=Workspace,
    dependencies=[Depends(require_workspace_access)],
    summary="Get workspace by ID",
    responses={404: {"description": "Workspace not found."}},
)
def get_workspace(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> Workspace:
    """Fetch a single workspace by ID."""
    ws = get_workspace_service(session, workspace_id)
    if ws is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return ws


@router.patch(
    "/{workspace_id}",
    response_model=Workspace,
    dependencies=[Depends(require_workspace_access)],
    summary="Update workspace metadata",
    responses={404: {"description": "Workspace not found."}},
)
def update_workspace(
    workspace_id: str,
    body: UpdateWorkspaceRequest,
    session: Session = Depends(get_session),
) -> Workspace:
    """Update workspace title, course code, or metadata."""
    ws = update_workspace_service(session, workspace_id, body)
    if ws is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return ws


@router.delete(
    "/{workspace_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_workspace_access)],
    summary="Delete a workspace",
    responses={404: {"description": "Workspace not found."}},
)
def delete_workspace(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> None:
    """Delete a workspace and its associated sources, questions, insights, and practice sets."""
    deleted = delete_workspace_service(session, workspace_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )


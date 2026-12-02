"""Shared route dependencies."""

from fastapi import Depends, HTTPException, status
from sqlmodel import Session
from app.infrastructure.db.models import UserModel, WorkspaceModel
from app.infrastructure.db.session import get_session
from app.services.auth_service import get_optional_user
from app.services.workspace_service import can_access_workspace


def require_workspace_access(
    workspace_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> None:
    """404 for a missing workspace and for somebody else's, so other users' ids are not revealed."""
    ws = session.get(WorkspaceModel, workspace_id)
    if ws is None or not can_access_workspace(ws, user.id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )


def require_export_access(
    workspace_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> None:
    """Same check for exports, where the id "all" means every workspace of the current user."""
    if workspace_id != "all":
        require_workspace_access(workspace_id, user, session)

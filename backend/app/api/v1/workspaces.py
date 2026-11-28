from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session
from app.infrastructure.db.session import get_session
from app.schemas.domain import (
    CreateWorkspaceRequest,
    UpdateWorkspaceRequest,
    Workspace,
)
from app.services.workspace_service import (
    create_workspace_service,
    delete_workspace_service,
    get_workspace_service,
    list_workspaces_service,
    update_workspace_service,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=list[Workspace])
def list_workspaces(session: Session = Depends(get_session)) -> list[Workspace]:
    return list_workspaces_service(session)


@router.post("", response_model=Workspace, status_code=status.HTTP_201_CREATED)
def create_workspace(
    body: CreateWorkspaceRequest,
    session: Session = Depends(get_session),
) -> Workspace:
    return create_workspace_service(session, body)


@router.get("/{workspace_id}", response_model=Workspace)
def get_workspace(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> Workspace:
    ws = get_workspace_service(session, workspace_id)
    if ws is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return ws


@router.patch("/{workspace_id}", response_model=Workspace)
def update_workspace(
    workspace_id: str,
    body: UpdateWorkspaceRequest,
    session: Session = Depends(get_session),
) -> Workspace:
    ws = update_workspace_service(session, workspace_id, body)
    if ws is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return ws


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> None:
    deleted = delete_workspace_service(session, workspace_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )


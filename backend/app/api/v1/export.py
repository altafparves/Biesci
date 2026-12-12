from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlmodel import Session
from app.api.deps import require_export_access
from app.infrastructure.db.models import UserModel
from app.infrastructure.db.session import get_session
from app.schemas.export import ExportJobResponse
from app.services.auth_service import get_optional_user
from app.services.plans import require_zip_export
from app.services.export_service import (
    build_workspace_export_zip,
    create_export_job_service,
    get_export_zip_for_job,
)

router = APIRouter(
    prefix="/workspaces/{workspace_id}/export",
    tags=["export"],
    dependencies=[Depends(require_export_access)],
)


def _zip_response(data: bytes, filename: str) -> Response:
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "",
    response_model=ExportJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Create ZIP export job",
    responses={
        402: {"description": "Plan does not include ZIP export (`upgrade_required`)."},
        404: {"description": "Workspace not found."},
    },
)
async def create_export_job(
    workspace_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> ExportJobResponse:
    """Queue an asynchronous ZIP export for a workspace (or `all` user workspaces)."""
    require_zip_export(user)
    job = await create_export_job_service(session, workspace_id, user.id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return job


@router.get(
    "/download",
    summary="Download workspace ZIP export",
    responses={
        200: {"content": {"application/zip": {}}, "description": "ZIP archive download."},
        402: {"description": "Plan does not include ZIP export (`upgrade_required`)."},
        404: {"description": "Workspace not found."},
    },
)
async def download_workspace_export(
    workspace_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> Response:
    """Build and immediately stream a ZIP archive of workspace files and extracted data."""
    require_zip_export(user)
    data = await build_workspace_export_zip(session, workspace_id, user.id)
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace '{workspace_id}' not found",
        )
    return _zip_response(data, f"biesci-{workspace_id}-export.zip")


@router.get(
    "/{job_id}",
    summary="Download completed export job",
    responses={
        200: {"content": {"application/zip": {}}, "description": "ZIP archive download."},
        404: {"description": "Export job not found."},
    },
)
def download_export_job(
    workspace_id: str,
    job_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> Response:
    """Download the ZIP archive produced by a previously queued export job."""
    data = get_export_zip_for_job(session, workspace_id, job_id, user.id)
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Export job '{job_id}' not found for workspace '{workspace_id}'",
        )
    return _zip_response(data, f"biesci-{workspace_id}-{job_id}.zip")


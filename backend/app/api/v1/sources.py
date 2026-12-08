from typing import Any, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from app.api.deps import require_workspace_access
from sqlmodel import Session
from app.infrastructure.db.models import UserModel
from app.infrastructure.db.session import get_session
from app.services.auth_service import get_optional_user
from app.services.plans import check_source_upload
from app.schemas.domain import CamelModel, ExamFile
from app.services.ingestion_service import (
    delete_source_service,
    get_source_status_service,
    ingest_source_batch_service,
    list_sources_service,
    retry_source_service,
    update_source_metadata_service,
)

router = APIRouter(
    prefix="/workspaces/{workspace_id}/sources",
    tags=["sources"],
    dependencies=[Depends(require_workspace_access)],
)


class UpdateSourceMetadataRequest(CamelModel):
    name: Optional[str] = None
    year: Optional[int] = None
    exam_type: Optional[str] = None
    lecturer: Optional[str] = None
    meta: Optional[str] = None


MAX_UPLOAD_FILE_BYTES = 25 * 1024 * 1024
MAX_UPLOAD_BATCH_FILES = 20


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def upload_sources(
    workspace_id: str,
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    if len(files) > MAX_UPLOAD_BATCH_FILES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Too many files in one upload (max {MAX_UPLOAD_BATCH_FILES}).",
        )
    check_source_upload(session, user, workspace_id, len(files))
    file_payloads: list[tuple[str, str, bytes]] = []
    for upload in files:
        content = await upload.read(MAX_UPLOAD_FILE_BYTES + 1)
        if len(content) > MAX_UPLOAD_FILE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File '{upload.filename or 'exam.pdf'}' exceeds the 25 MB limit.",
            )
        file_payloads.append(
            (upload.filename or "exam.pdf", upload.content_type or "application/octet-stream", content)
        )
    result = await ingest_source_batch_service(
        session,
        workspace_id=workspace_id,
        files=file_payloads,
    )
    background_tasks.add_task(result.pop("_work"))  # OCR and tagging run after the response is sent
    return result


@router.get("")
def list_sources(
    workspace_id: str,
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    return list_sources_service(session, workspace_id)


@router.get("/{source_id}/status")
def get_source_status(
    workspace_id: str,
    source_id: str,
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    return get_source_status_service(session, workspace_id, source_id)


@router.patch("/{source_id}", response_model=ExamFile)
def update_source_metadata(
    workspace_id: str,
    source_id: str,
    body: UpdateSourceMetadataRequest,
    session: Session = Depends(get_session),
) -> ExamFile:
    return update_source_metadata_service(
        session,
        workspace_id,
        source_id,
        body.model_dump(by_alias=True, exclude_none=True),
    )


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(
    workspace_id: str,
    source_id: str,
    session: Session = Depends(get_session),
) -> None:
    delete_source_service(session, workspace_id, source_id)


@router.post("/{source_id}/retry", response_model=ExamFile)
async def retry_source(
    workspace_id: str,
    source_id: str,
    session: Session = Depends(get_session),
) -> ExamFile:
    return await retry_source_service(session, workspace_id, source_id)


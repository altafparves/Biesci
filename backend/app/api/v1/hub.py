import asyncio
import json
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlmodel import Session, select
from app.api.deps import require_workspace_access
from app.infrastructure.db.models import UserModel, WorkspaceModel
from app.infrastructure.db.session import get_session
from app.services.auth_service import get_optional_user
from app.services.workspace_service import can_access_workspace, owned_by
from app.worker.hub import processing_hub
from app.worker.queue import job_queue

router = APIRouter(prefix="/hubs/processing", tags=["processing-hub"])


def _authorize_hub_workspace(
    session: Session,
    workspace_id: str,
    user: UserModel,
) -> Optional[set[str]]:
    """Verify workspace access for specific IDs, or return allowed workspace IDs for wildcard '*'."""
    if workspace_id != "*":
        require_workspace_access(workspace_id, user, session)
        return None
    allowed = session.exec(select(WorkspaceModel.id).where(owned_by(user.id))).all()
    return set(allowed)


@router.websocket("")
async def processing_websocket(
    websocket: WebSocket,
    workspace_id: str = Query(default="*", alias="workspaceId"),
    token: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> None:
    auth_header = websocket.headers.get("authorization", "")
    bearer_token = token or (auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else None)
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=bearer_token) if bearer_token else None
    try:
        user = get_optional_user(credentials=creds, session=session)
        allowed_ids = _authorize_hub_workspace(session, workspace_id, user)
    except HTTPException:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    queue = processing_hub.subscribe(workspace_id)
    try:
        while True:
            event = await queue.get()
            if allowed_ids is not None and event.get("workspaceId") not in allowed_ids:
                continue
            await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
    finally:
        processing_hub.unsubscribe(workspace_id, queue)


@router.get(
    "/stream",
    summary="Stream processing events (SSE)",
    responses={200: {"content": {"text/event-stream": {}}, "description": "Server-Sent Events stream."}},
)
async def processing_sse_stream(
    workspace_id: str = Query(default="*", alias="workspaceId"),
    once: bool = Query(default=False, description="Flush recent events and close (useful for tests/polling)"),
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> StreamingResponse:
    allowed_ids = _authorize_hub_workspace(session, workspace_id, user)

    async def event_generator():
        recent = processing_hub.get_recent_events(workspace_id)
        if allowed_ids is not None:
            recent = [ev for ev in recent if ev.get("workspaceId") in allowed_ids]
        for ev in recent:
            yield f"event: {ev['event']}\ndata: {json.dumps(ev)}\n\n"
        if once:
            if not recent:
                yield f"event: connected\ndata: {json.dumps({'workspaceId': workspace_id})}\n\n"
            return

        queue = processing_hub.subscribe(workspace_id)
        try:
            while True:
                try:
                    ev = await asyncio.wait_for(queue.get(), timeout=15.0)
                    if allowed_ids is not None and ev.get("workspaceId") not in allowed_ids:
                        continue
                    yield f"event: {ev['event']}\ndata: {json.dumps(ev)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            processing_hub.unsubscribe(workspace_id, queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get(
    "/jobs/{job_id}",
    summary="Get background job status",
    responses={404: {"description": "Processing job not found."}},
)
def get_processing_job(
    job_id: str,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    job = job_queue.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Processing job '{job_id}' not found",
        )
    ws = session.get(WorkspaceModel, job.workspace_id)
    if ws is None or not can_access_workspace(ws, user.id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Processing job '{job_id}' not found",
        )
    return {
        "id": job.id,
        "workspaceId": job.workspace_id,
        "jobType": job.job_type,
        "status": job.status,
        "progressPct": job.progress_pct,
        "resultPayload": job.result_payload,
        "errorMessage": job.error_message,
        "createdAt": job.created_at.isoformat(),
        "updatedAt": job.updated_at.isoformat(),
    }


@router.get(
    "/events",
    summary="List recent processing events",
)
def list_recent_events(
    workspace_id: str = Query(default="algo", alias="workspaceId"),
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> list[dict[str, Any]]:
    allowed_ids = _authorize_hub_workspace(session, workspace_id, user)
    events = processing_hub.get_recent_events(workspace_id)
    if allowed_ids is not None:
        return [ev for ev in events if ev.get("workspaceId") in allowed_ids]
    return events

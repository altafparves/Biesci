import asyncio
import json
from typing import Any
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.responses import StreamingResponse
from app.worker.hub import processing_hub
from app.worker.queue import job_queue

router = APIRouter(prefix="/hubs/processing", tags=["processing-hub"])


@router.websocket("")
async def processing_websocket(
    websocket: WebSocket,
    workspace_id: str = Query(default="*", alias="workspaceId"),
) -> None:
    await websocket.accept()
    queue = processing_hub.subscribe(workspace_id)
    try:
        while True:
            event = await queue.get()
            await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
    finally:
        processing_hub.unsubscribe(workspace_id, queue)


@router.get("/stream")
async def processing_sse_stream(
    workspace_id: str = Query(default="*", alias="workspaceId"),
    once: bool = Query(default=False, description="Flush recent events and close (useful for tests/polling)"),
) -> StreamingResponse:
    async def event_generator():
        recent = processing_hub.get_recent_events(workspace_id)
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
                    yield f"event: {ev['event']}\ndata: {json.dumps(ev)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            processing_hub.unsubscribe(workspace_id, queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/jobs/{job_id}")
def get_processing_job(job_id: str) -> dict[str, Any]:
    job = job_queue.get_job(job_id)
    if job is None:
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


@router.get("/events")
def list_recent_events(
    workspace_id: str = Query(default="algo", alias="workspaceId"),
) -> list[dict[str, Any]]:
    return processing_hub.get_recent_events(workspace_id)

from datetime import datetime, timezone
import re
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session
from app.db import (
    delete_workspace_entity,
    get_session,
    get_workspace_entity,
    list_workspace_entities,
    save_workspace_entity,
)
from app.schemas import (
    CreateWorkspaceRequest,
    ExamContext,
    ExamFile,
    SearchResult,
    UpdateWorkspaceRequest,
    Workspace,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "workspace"


@router.get("", response_model=list[Workspace])
def list_workspaces(session: Optional[Session] = Depends(get_session)) -> list[Workspace]:
    return list_workspace_entities(session)


@router.post("", response_model=Workspace, status_code=status.HTTP_201_CREATED)
def create_workspace(
    body: CreateWorkspaceRequest,
    session: Optional[Session] = Depends(get_session),
) -> Workspace:
    year = datetime.now(timezone.utc).year
    ws_id = f"{_slugify(body.name)}-{uuid.uuid4().hex[:8]}"
    files = [
        ExamFile(
            id=f"new-{idx}",
            name=file_name,
            year=year,
            meta="Uploaded just now",
            status="done",
        )
        for idx, file_name in enumerate(body.file_names)
    ]
    ws = Workspace(
        id=ws_id,
        name=body.name.strip() or "Untitled",
        question_count=0,
        last_activity="Just now",
        file_count=len(files),
        ready=len(files),
        needs_review=0,
        failed=0,
        context=ExamContext(exam_type="Final", lecturer="", date="", days_left=0),
        files=files,
        years=[year] if files else [],
        topic_map=[],
        dossiers=[],
        predictions=[],
        practice_set=[],
    )
    return save_workspace_entity(session, ws)


@router.get("/{workspace_id}", response_model=Workspace)
def get_workspace(
    workspace_id: str,
    session: Optional[Session] = Depends(get_session),
) -> Workspace:
    ws = get_workspace_entity(session, workspace_id)
    if ws is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Workspace '{workspace_id}' not found")
    return ws


@router.patch("/{workspace_id}", response_model=Workspace)
def update_workspace(
    workspace_id: str,
    body: UpdateWorkspaceRequest,
    session: Optional[Session] = Depends(get_session),
) -> Workspace:
    ws = get_workspace_entity(session, workspace_id)
    if ws is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Workspace '{workspace_id}' not found")
    if body.name is not None and body.name.strip():
        ws.name = body.name.strip()
    if body.context is not None:
        ws.context = body.context
    ws.last_activity = "Just now"
    return save_workspace_entity(session, ws)


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: str,
    session: Optional[Session] = Depends(get_session),
) -> None:
    deleted = delete_workspace_entity(session, workspace_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Workspace '{workspace_id}' not found")


search_router = APIRouter(tags=["search"])


@search_router.get("/search", response_model=list[SearchResult])
def search_across_workspaces(
    q: str = Query(default="", description="Cross-workspace search query (F11)"),
    session: Optional[Session] = Depends(get_session),
) -> list[SearchResult]:
    needle = q.strip().lower()
    if not needle:
        return []

    def matches(*parts: object) -> bool:
        return any(needle in str(part or "").lower() for part in parts)

    results: list[SearchResult] = []
    for ws in list_workspace_entities(session):
        for file in ws.files:
            for rq in file.review_questions or []:
                if matches(rq.text, rq.tags.topic.value, rq.tags.lecturer.value, file.year, ws.name):
                    results.append(
                        SearchResult(
                            workspace_id=ws.id,
                            workspace_name=ws.name,
                            kind="question",
                            text=rq.text,
                            topic=rq.tags.topic.value,
                            year=file.year,
                            lecturer=rq.tags.lecturer.value,
                        )
                    )
        for pq in ws.practice_set:
            if matches(pq.prompt, pq.topic, ws.name):
                results.append(
                    SearchResult(
                        workspace_id=ws.id,
                        workspace_name=ws.name,
                        kind="question",
                        text=pq.prompt,
                        topic=pq.topic,
                    )
                )
        for pred in ws.predictions:
            if matches(pred.question, pred.topic, ws.name):
                results.append(
                    SearchResult(
                        workspace_id=ws.id,
                        workspace_name=ws.name,
                        kind="insight",
                        text=pred.question,
                        topic=pred.topic,
                    )
                )
        for row in ws.topic_map:
            if matches(row.topic):
                total = sum(row.counts.values())
                results.append(
                    SearchResult(
                        workspace_id=ws.id,
                        workspace_name=ws.name,
                        kind="insight",
                        text=f"{row.topic}: {total} questions across {len(ws.years)} years",
                        topic=row.topic,
                    )
                )
    return results

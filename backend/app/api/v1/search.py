from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlmodel import Session
from app.infrastructure.db.models import UserModel
from app.infrastructure.db.session import get_session
from app.schemas.domain import SearchResult
from app.services.auth_service import get_optional_user
from app.services.search_service import search_across_workspaces_service

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=list[SearchResult])
async def global_search(
    q: str = Query(default=""),
    workspace: Optional[str] = Query(default=None),
    course: Optional[str] = Query(default=None),
    topic: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    lecturer: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> list[SearchResult]:
    return await search_across_workspaces_service(
        session,
        user_id=user.id,
        q=q,
        workspace=workspace,
        course=course,
        topic=topic,
        year=year,
        lecturer=lecturer,
        limit=limit,
    )


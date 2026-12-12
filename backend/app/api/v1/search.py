from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlmodel import Session
from app.infrastructure.db.models import UserModel
from app.infrastructure.db.session import get_session
from app.schemas.domain import SearchResult
from app.services.auth_service import get_optional_user
from app.services.search_service import search_across_workspaces_service

router = APIRouter(prefix="/search", tags=["search"])


@router.get(
    "",
    response_model=list[SearchResult],
    summary="Search questions across workspaces",
)
async def global_search(
    q: str = Query(default="", description="Keyword or semantic search query."),
    workspace: Optional[str] = Query(default=None, description="Filter by workspace ID."),
    course: Optional[str] = Query(default=None, description="Filter by course tag."),
    topic: Optional[str] = Query(default=None, description="Filter by topic tag."),
    year: Optional[int] = Query(default=None, description="Filter by exam year."),
    lecturer: Optional[str] = Query(default=None, description="Filter by lecturer."),
    limit: int = Query(default=50, ge=1, le=200, description="Maximum number of results to return."),
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> list[SearchResult]:
    """Search extracted exam questions across all workspaces owned by the current user."""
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


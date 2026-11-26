from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class WorkspaceRecord(SQLModel, table=True):
    """Supabase PostgreSQL table storing per-course workspace state and JSONB document/insight trees."""

    __tablename__ = "workspaces"

    id: str = Field(primary_key=True, index=True)
    user_id: Optional[str] = Field(default=None, index=True)
    name: str = Field(index=True)
    question_count: int = Field(default=0)
    last_activity: str = Field(default="Just now")
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

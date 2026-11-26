import logging
from typing import Generator, Optional
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine, select
from app.config import get_settings
from app.models import WorkspaceRecord, utc_now
from app.schemas import Workspace
from app.seed import build_seed_workspaces

logger = logging.getLogger(__name__)

_engine: Optional[Engine] = None
_memory_store: dict[str, Workspace] = {}


def _normalize_postgres_url(url: str) -> str:
    """Ensures SQLAlchemy uses psycopg v3 driver for postgresql:// URLs from Supabase."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def get_engine() -> Optional[Engine]:
    global _engine
    settings = get_settings()
    if not settings.database_url:
        return None
    if _engine is None:
        db_url = _normalize_postgres_url(settings.database_url)
        _engine = create_engine(db_url, pool_pre_ping=True)
    return _engine


def init_db() -> None:
    """Initializes Supabase PostgreSQL tables (or seeds in-memory store if DATABASE_URL is unset)."""
    engine = get_engine()
    seed_items = build_seed_workspaces()
    if engine is None:
        if not _memory_store:
            for ws in seed_items:
                _memory_store[ws.id] = ws
        return

    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            existing = session.exec(select(WorkspaceRecord)).first()
            if existing is None:
                for ws in seed_items:
                    record = WorkspaceRecord(
                        id=ws.id,
                        name=ws.name,
                        question_count=ws.question_count,
                        last_activity=ws.last_activity,
                        payload=ws.model_dump(by_alias=True, exclude_none=True),
                    )
                    session.add(record)
                session.commit()
    except Exception as exc:
        logger.warning("Supabase DB unavailable (%s); falling back to seeded memory store.", exc)
        if not _memory_store:
            for ws in seed_items:
                _memory_store[ws.id] = ws


def get_session() -> Generator[Optional[Session], None, None]:
    engine = get_engine()
    if engine is None:
        yield None
        return
    try:
        with Session(engine) as session:
            yield session
    except Exception:
        yield None


def list_workspace_entities(session: Optional[Session]) -> list[Workspace]:
    if session is not None:
        try:
            records = session.exec(select(WorkspaceRecord)).all()
            if records:
                return [Workspace.model_validate(r.payload) for r in records]
        except Exception as exc:
            logger.warning("Failed to query Supabase workspaces (%s); using fallback store.", exc)
    if not _memory_store:
        init_db()
    return list(_memory_store.values())


def get_workspace_entity(session: Optional[Session], workspace_id: str) -> Optional[Workspace]:
    if session is not None:
        try:
            record = session.get(WorkspaceRecord, workspace_id)
            if record is not None:
                return Workspace.model_validate(record.payload)
        except Exception as exc:
            logger.warning("Failed to query workspace %s (%s); using fallback store.", workspace_id, exc)
    if not _memory_store:
        init_db()
    return _memory_store.get(workspace_id)


def save_workspace_entity(session: Optional[Session], ws: Workspace) -> Workspace:
    _memory_store[ws.id] = ws
    if session is not None:
        try:
            payload = ws.model_dump(by_alias=True, exclude_none=True)
            record = session.get(WorkspaceRecord, ws.id)
            if record is None:
                record = WorkspaceRecord(
                    id=ws.id,
                    name=ws.name,
                    question_count=ws.question_count,
                    last_activity=ws.last_activity,
                    payload=payload,
                )
                session.add(record)
            else:
                record.name = ws.name
                record.question_count = ws.question_count
                record.last_activity = ws.last_activity
                record.payload = payload
                record.updated_at = utc_now()
                session.add(record)
            session.commit()
        except Exception as exc:
            logger.warning("Failed to persist workspace %s to Supabase (%s).", ws.id, exc)
    return ws


def delete_workspace_entity(session: Optional[Session], workspace_id: str) -> bool:
    existed = workspace_id in _memory_store
    _memory_store.pop(workspace_id, None)
    if session is not None:
        try:
            record = session.get(WorkspaceRecord, workspace_id)
            if record is not None:
                session.delete(record)
                session.commit()
                return True
        except Exception as exc:
            logger.warning("Failed to delete workspace %s from Supabase (%s).", workspace_id, exc)
    return existed

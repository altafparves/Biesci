from collections.abc import Generator
import os
from pathlib import Path
from typing import Optional
from sqlalchemy import event, inspect, text
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine
from app.config import get_settings
from app.infrastructure.db import models as _models  # noqa: F401

_engine: Optional[Engine] = None


def normalize_database_url(raw_url: str) -> str:
    """Normalizes Supabase postgres:// or postgresql:// URLs to postgresql+psycopg://."""
    url = (raw_url or "").strip()
    if not url:
        default_sqlite = Path(__file__).resolve().parents[3] / ".biesci_local.db"
        return f"sqlite:///{default_sqlite}"
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def _enable_sqlite_wal(dbapi_connection, _record) -> None:
    """Write-ahead logging lets reads continue while another request is writing."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


def _build_engine(db_url: str) -> Engine:
    normalized = normalize_database_url(db_url)
    if normalized.startswith("sqlite"):
        engine = create_engine(
            normalized,
            # Wait for a competing writer instead of failing with "database is locked".
            connect_args={"check_same_thread": False, "timeout": 30},
        )
        event.listen(engine, "connect", _enable_sqlite_wal)
        return engine
    connect_args = {}
    if ":6543" in normalized:
        connect_args["prepare_threshold"] = None
    return create_engine(
        normalized,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        env_url = os.environ.get("DATABASE_URL") or get_settings().database_url
        _engine = _build_engine(env_url)
    return _engine


def reset_engine_for_tests(sqlite_url: str) -> Engine:
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = _build_engine(sqlite_url)
    SQLModel.metadata.create_all(_engine)
    return _engine


# Columns added after the first release; create_all() never alters existing tables.
_ADDED_COLUMNS = (
    ("users", "plan", "VARCHAR NOT NULL DEFAULT 'free'"),
    ("users", "practice_month", "VARCHAR NOT NULL DEFAULT ''"),
    ("users", "practice_used", "INTEGER NOT NULL DEFAULT 0"),
    ("workspaces", "prediction_runs", "INTEGER NOT NULL DEFAULT 0"),
)


def add_missing_columns(engine: Engine) -> None:
    inspector = inspect(engine)
    for table, column, ddl in _ADDED_COLUMNS:
        if table not in inspector.get_table_names():
            continue
        if column in {c["name"] for c in inspector.get_columns(table)}:
            continue
        with engine.begin() as conn:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))


def init_db() -> None:
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    add_missing_columns(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(get_engine()) as session:
        yield session


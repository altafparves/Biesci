from datetime import datetime, timezone
import sys
import time
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.config import Settings, get_settings as _default_get_settings
from app.infrastructure.db.session import get_engine
from app.schemas.health import (
    DependencyCheck,
    HealthChecks,
    HealthResponse,
    LivenessResponse,
    ReadinessResponse,
)

router = APIRouter(prefix="/health", tags=["health"])

API_VERSION = "1.0.0"
SERVICE_NAME = "biesci-fastapi"
_START_MONOTONIC = time.monotonic()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resolve_settings() -> Settings:
    main_mod = sys.modules.get("app.main")
    getter = getattr(main_mod, "get_settings", None) if main_mod is not None else None
    if callable(getter):
        return getter()
    return _default_get_settings()


def _check_database() -> DependencyCheck:
    started = time.perf_counter()
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return DependencyCheck(
            status="ok",
            latency_ms=latency_ms,
            details={"dialect": engine.dialect.name},
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return DependencyCheck(
            status="degraded",
            latency_ms=latency_ms,
            error=str(exc),
        )


def _check_storage(settings: Settings) -> DependencyCheck:
    has_supabase = bool(
        settings.supabase_url
        and (settings.supabase_service_role_key or settings.supabase_anon_key)
    )
    if has_supabase:
        return DependencyCheck(
            status="ok",
            details={
                "backend": "supabase",
                "bucket": settings.supabase_storage_bucket,
            },
        )
    return DependencyCheck(
        status="ok",
        details={"backend": "local"},
    )


def _check_llm(settings: Settings) -> DependencyCheck:
    provider = settings.active_llm_provider
    return DependencyCheck(
        status="ok" if provider != "heuristic" else "unconfigured",
        details={
            "provider": provider,
            "mode": "ai" if provider != "heuristic" else "heuristic-fallback",
        },
    )


@router.get(
    "",
    response_model=HealthResponse,
    summary="Full backend health status",
    description=(
        "Returns overall service health, database connectivity latency, storage backend, "
        "active LLM provider configuration, and process uptime. Returns HTTP 503 if the "
        "database check fails."
    ),
    responses={
        200: {"description": "Service and database are healthy."},
        503: {"description": "One or more critical dependencies (e.g., database) are degraded."},
    },
)
def health_check() -> HealthResponse | JSONResponse:
    settings = _resolve_settings()
    db_check = _check_database()
    storage_check = _check_storage(settings)
    llm_check = _check_llm(settings)
    overall_status = "ok" if db_check.status == "ok" else "degraded"

    payload = HealthResponse(
        status=overall_status,
        service=SERVICE_NAME,
        version=API_VERSION,
        environment=settings.app_env,
        timestamp=_utc_now_iso(),
        uptime_seconds=round(time.monotonic() - _START_MONOTONIC, 2),
        active_llm_provider=settings.active_llm_provider,
        openrouter_vision_model=settings.openrouter_vision_model,
        openrouter_reasoning_model=settings.openrouter_reasoning_model,
        openrouter_embedding_model=settings.openrouter_embedding_model,
        checks=HealthChecks(
            database=db_check,
            storage=storage_check,
            llm=llm_check,
        ),
    )
    if overall_status != "ok":
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(by_alias=True),
        )
    return payload


@router.get(
    "/live",
    response_model=LivenessResponse,
    summary="Liveness probe",
    description="Fast process liveness check with no external dependency calls.",
)
def liveness_probe() -> LivenessResponse:
    return LivenessResponse(
        status="ok",
        service=SERVICE_NAME,
        timestamp=_utc_now_iso(),
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
    description="Verifies that the database connection is ready to serve traffic. Returns HTTP 503 if unavailable.",
    responses={
        200: {"description": "Database connection is ready."},
        503: {"description": "Database connection failed."},
    },
)
def readiness_probe() -> ReadinessResponse | JSONResponse:
    db_check = _check_database()
    overall_status = "ok" if db_check.status == "ok" else "degraded"
    payload = ReadinessResponse(
        status=overall_status,
        service=SERVICE_NAME,
        timestamp=_utc_now_iso(),
        database=db_check,
    )
    if overall_status != "ok":
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(by_alias=True),
        )
    return payload

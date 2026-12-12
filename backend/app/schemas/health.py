from typing import Any, Literal, Optional
from app.schemas.domain import CamelModel


HealthStatus = Literal["ok", "degraded"]
CheckStatus = Literal["ok", "degraded", "unconfigured"]


class DependencyCheck(CamelModel):
    """Status of an individual backend dependency."""

    status: CheckStatus
    latency_ms: Optional[float] = None
    details: Optional[dict[str, Any]] = None
    error: Optional[str] = None


class HealthChecks(CamelModel):
    """Aggregated dependency health checks."""

    database: DependencyCheck
    storage: DependencyCheck
    llm: DependencyCheck


class HealthResponse(CamelModel):
    """Comprehensive backend health check payload."""

    status: HealthStatus
    service: str = "biesci-fastapi"
    version: str
    environment: str
    timestamp: str
    uptime_seconds: float
    active_llm_provider: str
    openrouter_vision_model: str
    openrouter_reasoning_model: str
    openrouter_embedding_model: str
    checks: HealthChecks


class LivenessResponse(CamelModel):
    """Lightweight liveness probe payload."""

    status: Literal["ok"] = "ok"
    service: str = "biesci-fastapi"
    timestamp: str


class ReadinessResponse(CamelModel):
    """Readiness probe payload verifying database connectivity."""

    status: HealthStatus
    service: str = "biesci-fastapi"
    timestamp: str
    database: DependencyCheck


class RootInfoResponse(CamelModel):
    """Root service discovery payload."""

    service: str
    version: str
    environment: str
    docs_url: str
    redoc_url: str
    openapi_url: str
    health_url: str

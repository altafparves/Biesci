from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session
from app.api.v1.auth import router as auth_router
from app.api.v1.exam_context import router as exam_context_router
from app.api.v1.export import router as export_router
from app.api.v1.health import API_VERSION, SERVICE_NAME, router as health_router
from app.api.v1.hub import router as hub_router
from app.api.v1.insights import router as insights_router
from app.api.v1.plans import router as plans_router
from app.api.v1.practice_sets import router as practice_sets_router
from app.api.v1.questions import router as questions_router
from app.api.v1.search import router as search_router
from app.api.v1.sources import router as sources_router
from app.api.v1.users import router as users_router
from app.api.v1.workspaces import router as workspaces_router
from app.config import get_settings
from app.infrastructure.db.seed import apply_demo_plans, seed_initial_data
from app.infrastructure.db.session import get_engine, init_db
from app.schemas.health import RootInfoResponse

API_DESCRIPTION = """
Backend REST & WebSocket API for **Biesci** — turning scattered past exam files (`PDF`, `JPG`, `PNG`, `HEIC`)
into a searchable per-course question bank with OCR extraction, AI topic tagging, cross-year Topic Maps,
Lecturer Dossiers, ranked Exam Predictions, and style-matched Practice Sets.

### Key Conventions
- **Authentication:** Use `POST /api/v1/auth/login` or `POST /api/v1/auth/register` to obtain a JWT access token,
  then pass `Authorization: Bearer <token>`. Workspace endpoints also fall back to the seeded demo user when no token is sent.
- **Subscription Plans:** Plan limits (`free`, `cram`, `ace`) are enforced server-side. Blocked actions return
  HTTP `402` with `{"detail": {"code": "upgrade_required", "feature": "...", "requiredPlan": "...", "message": "..."}}`.
- **Health & Probes:** `GET /api/v1/health` (full dependency check), `GET /api/v1/health/live`, and `GET /api/v1/health/ready`.
- **Real-Time Processing:** Subscribe to ingestion/OCR job updates via WebSocket (`/api/v1/hubs/processing`) or SSE (`/api/v1/hubs/processing/stream`).
""".strip()

TAGS_METADATA = [
    {"name": "health", "description": "Service discovery, health status, liveness, and readiness probes."},
    {"name": "auth", "description": "User registration, login, token refresh, logout, and current session."},
    {"name": "users", "description": "Authenticated user profile management and account deletion."},
    {"name": "plans", "description": "Public subscription plan catalog, features, and machine-readable limits."},
    {"name": "workspaces", "description": "Per-course workspace CRUD operations."},
    {"name": "exam-context", "description": "Upcoming exam date, notes, and weightings per workspace."},
    {"name": "sources", "description": "Multi-file exam upload, OCR ingestion status, metadata updates, and retries."},
    {"name": "questions", "description": "Extracted question listing, editing, and low-confidence tag review."},
    {"name": "insights", "description": "Topic Map, Lecturer Dossiers, Exam Predictions, and on-demand regeneration."},
    {"name": "practice-sets", "description": "Style-matched practice set generation, answers, and self-report ratings."},
    {"name": "search", "description": "Cross-workspace semantic and keyword question search."},
    {"name": "export", "description": "Workspace and account-wide ZIP export jobs and downloads."},
    {"name": "processing-hub", "description": "Real-time WebSocket, SSE stream, and job/event inspection for background tasks."},
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with Session(get_engine()) as session:
        seed_initial_data(session)
        apply_demo_plans(session)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    if (
        settings.app_env.lower() == "production"
        and not settings.supabase_jwt_secret
        and settings.jwt_secret_key == "biesci-dev-jwt-secret-key-change-in-production"
    ):
        raise RuntimeError("Production requires JWT_SECRET_KEY or SUPABASE_JWT_SECRET to be configured.")
    application = FastAPI(
        title="Biesci Exam Intelligence API",
        summary="Exam intelligence, OCR question extraction, insights, and practice generation API.",
        description=API_DESCRIPTION,
        version=API_VERSION,
        openapi_tags=TAGS_METADATA,
        contact={"name": "Biesci Team (Group Hallow — DTETI UGM)"},
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        swagger_ui_parameters={
            "persistAuthorization": True,
            "docExpansion": "list",
            "filter": True,
            "displayRequestDuration": True,
        },
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get(
        "/",
        response_model=RootInfoResponse,
        tags=["health"],
        summary="API root & documentation links",
        description="Returns service metadata and links to Swagger UI, ReDoc, OpenAPI schema, and health status.",
    )
    def root_info() -> RootInfoResponse:
        s = get_settings()
        return RootInfoResponse(
            service=SERVICE_NAME,
            version=API_VERSION,
            environment=s.app_env,
            docs_url="/docs",
            redoc_url="/redoc",
            openapi_url="/openapi.json",
            health_url="/api/v1/health",
        )

    application.include_router(health_router, prefix="/api/v1")
    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(plans_router, prefix="/api/v1")
    application.include_router(users_router, prefix="/api/v1")
    application.include_router(workspaces_router, prefix="/api/v1")
    application.include_router(exam_context_router, prefix="/api/v1")
    application.include_router(insights_router, prefix="/api/v1")
    application.include_router(sources_router, prefix="/api/v1")
    application.include_router(questions_router, prefix="/api/v1")
    application.include_router(practice_sets_router, prefix="/api/v1")
    application.include_router(search_router, prefix="/api/v1")
    application.include_router(export_router, prefix="/api/v1")
    application.include_router(hub_router, prefix="/api/v1")
    return application


app = create_app()


from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session
from app.api.v1.auth import router as auth_router
from app.api.v1.exam_context import router as exam_context_router
from app.api.v1.export import router as export_router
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
        version="1.0.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/api/v1/health", tags=["health"])
    def health_check() -> dict[str, object]:
        s = get_settings()
        return {
            "status": "ok",
            "service": "biesci-fastapi",
            "activeLlmProvider": s.active_llm_provider,
            "openrouterVisionModel": s.openrouter_vision_model,
            "openrouterReasoningModel": s.openrouter_reasoning_model,
            "openrouterEmbeddingModel": s.openrouter_embedding_model,
        }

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


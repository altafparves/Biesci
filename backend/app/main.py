from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.db import get_engine, init_db
from app.routers.workspaces import router as workspaces_router, search_router
from app.services.llm import get_llm_targets
from app.services.supabase_client import get_supabase_client


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Biesci API",
        description="FastAPI + Supabase + Multi-Provider Vision/LLM Backend for Biesci",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/v1/health", tags=["health"])
    def health_check() -> dict[str, object]:
        targets = get_llm_targets()
        return {
            "status": "ok",
            "service": "biesci-fastapi",
            "databaseConfigured": get_engine() is not None,
            "supabaseClientConfigured": get_supabase_client() is not None,
            "activeLlmProvider": settings.active_llm_provider,
            "llmChain": [t.provider for t in targets],
        }

    app.include_router(workspaces_router, prefix="/api/v1")
    app.include_router(search_router, prefix="/api/v1")
    return app


app = create_app()

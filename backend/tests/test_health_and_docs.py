"""Tests for Swagger/OpenAPI documentation, root discovery, and health status endpoints."""

import os
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_health_docs.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app

    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_root_discovery_links_docs_and_health(client):
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert body["service"] == "biesci-fastapi"
    assert body["version"] == "1.0.0"
    assert body["docsUrl"] == "/docs"
    assert body["redocUrl"] == "/redoc"
    assert body["openapiUrl"] == "/openapi.json"
    assert body["healthUrl"] == "/api/v1/health"


def test_health_reports_dependency_checks(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "biesci-fastapi"
    assert body["version"] == "1.0.0"
    assert "timestamp" in body
    assert isinstance(body["uptimeSeconds"], float)
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["database"]["details"]["dialect"] == "sqlite"
    assert isinstance(body["checks"]["database"]["latencyMs"], float)
    assert body["checks"]["storage"]["status"] == "ok"
    assert body["checks"]["llm"]["provider"] if "provider" in body["checks"]["llm"] else "provider" in body["checks"]["llm"]["details"]


def test_liveness_and_readiness_probes_ok(client):
    live = client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    ready_body = ready.json()
    assert ready_body["status"] == "ok"
    assert ready_body["database"]["status"] == "ok"


def test_health_and_ready_return_503_when_database_fails(client, monkeypatch):
    from app.api.v1 import health as health_mod

    def _broken_engine():
        raise RuntimeError("database connection refused")

    monkeypatch.setattr(health_mod, "get_engine", _broken_engine)

    res = client.get("/api/v1/health")
    assert res.status_code == 503
    body = res.json()
    assert body["status"] == "degraded"
    assert body["checks"]["database"]["status"] == "degraded"
    assert "database connection refused" in body["checks"]["database"]["error"]

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 503
    assert ready.json()["status"] == "degraded"


def test_openapi_schema_and_swagger_ui_available(client):
    schema_res = client.get("/openapi.json")
    assert schema_res.status_code == 200
    spec = schema_res.json()
    assert spec["openapi"].startswith("3.")
    assert spec["info"]["title"] == "Biesci Exam Intelligence API"
    assert spec["info"]["version"] == "1.0.0"

    tag_names = {t["name"] for t in spec.get("tags", [])}
    assert {
        "health",
        "auth",
        "users",
        "plans",
        "workspaces",
        "exam-context",
        "sources",
        "questions",
        "insights",
        "practice-sets",
        "search",
        "export",
        "processing-hub",
    }.issubset(tag_names)

    security_schemes = spec.get("components", {}).get("securitySchemes", {})
    assert "BearerAuth" in security_schemes

    paths = spec.get("paths", {})
    assert "/api/v1/health" in paths
    assert "/api/v1/health/live" in paths
    assert "/api/v1/health/ready" in paths
    assert "/api/v1/workspaces" in paths

    docs_res = client.get("/docs")
    assert docs_res.status_code == 200
    assert "swagger-ui" in docs_res.text.lower()

    redoc_res = client.get("/redoc")
    assert redoc_res.status_code == 200
    assert "redoc" in redoc_res.text.lower()

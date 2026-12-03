"""Tests for BE-01: Normalized 10-Table Relational Schema & Workspace Isolation API."""

import os
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_be01.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app

    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_eleven_normalized_tables_registered(client):
    table_names = set(SQLModel.metadata.tables.keys())
    expected = {
        "users",
        "workspaces",
        "exam_contexts",
        "source_files",
        "questions",
        "question_tags",
        "topic_stats",
        "lecturer_dossiers",
        "predicted_questions",
        "practice_sets",
        "practice_items",
        "processing_jobs",
    }
    assert expected.issubset(table_names)
    # Check QuestionModel has flexible JSON embedding column (e.g. qwen/qwen3-embedding-8b)
    q_cols = set(SQLModel.metadata.tables["questions"].columns.keys())
    assert "embedding" in q_cols


def test_health_reports_openrouter_option1_defaults(client, monkeypatch):
    from app import main as app_main
    from app.config import Settings, get_settings

    for env_key in (
        "OPENROUTER_VISION_MODEL",
        "OPENROUTER_REASONING_MODEL",
        "OPENROUTER_EMBEDDING_MODEL",
        "OPENROUTER_FALLBACK_VISION_MODEL",
        "OPENROUTER_FALLBACK_FREE_MODEL",
    ):
        monkeypatch.delenv(env_key, raising=False)
    get_settings.cache_clear()
    monkeypatch.setattr(app_main, "get_settings", lambda: Settings(_env_file=None))
    try:
        res = client.get("/api/v1/health")
    finally:
        get_settings.cache_clear()

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["openrouterVisionModel"] == "google/gemini-2.5-flash-lite"
    assert body["openrouterReasoningModel"] == "deepseek/deepseek-v4.1-flash"
    assert body["openrouterEmbeddingModel"] == "qwen/qwen3-embedding-8b"


def test_list_and_get_seeded_workspaces_match_frontend_types(client):
    res = client.get("/api/v1/workspaces")
    assert res.status_code == 200
    workspaces = res.json()
    assert len(workspaces) == 5
    ids = [w["id"] for w in workspaces]
    assert "algo" in ids
    assert "db" in ids
    assert "net" in ids
    assert "linalg" in ids
    assert "untitled" in ids

    algo_res = client.get("/api/v1/workspaces/algo")
    assert algo_res.status_code == 200
    algo = algo_res.json()
    assert algo["name"] == "Algorithms and Data Structure"
    assert algo["questionCount"] == 84
    assert algo["fileCount"] == 12
    assert algo["ready"] == 10
    assert algo["needsReview"] == 1
    assert algo["failed"] == 1
    assert len(algo["topicMap"]) == 8
    assert len(algo["dossiers"]) == 2
    assert len(algo["predictions"]) == 4
    assert algo["predictionTotal"] == 12
    assert len(algo["practiceSet"]) == 8

    # Check Final_2024.png has low-confidence Question 4
    f3 = next(f for f in algo["files"] if f["name"] == "Final_2024.png")
    assert f3["status"] == "needs_review"
    assert len(f3["reviewQuestions"]) == 1
    rq = f3["reviewQuestions"][0]
    assert rq["id"] == "q-final-2024-4"
    assert rq["tags"]["topic"]["value"] == "Graph Traversal"
    assert rq["tags"]["topic"]["confidence"] == 62
    assert rq["tags"]["topic"]["lowConfidence"] is True


def test_create_workspace_auto_infers_course_name_from_filename(client):
    res = client.post(
        "/api/v1/workspaces",
        json={
            "name": "Untitled",
            "fileNames": ["Operating_Systems_Final_2025.pdf", "OS_Midterm_2024.pdf"],
        },
    )
    assert res.status_code == 201
    created = res.json()
    assert created["name"] == "Operating Systems"
    assert created["fileCount"] == 2

    # Rename workspace
    wid = created["id"]
    patch_res = client.patch(
        f"/api/v1/workspaces/{wid}",
        json={"name": "Advanced Operating Systems"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Advanced Operating Systems"

    # Delete workspace
    del_res = client.delete(f"/api/v1/workspaces/{wid}")
    assert del_res.status_code == 204
    get_res = client.get(f"/api/v1/workspaces/{wid}")
    assert get_res.status_code == 404


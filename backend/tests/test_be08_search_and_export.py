"""Tests for BE-08: Cross-Workspace Hybrid Filtered Search (F11) & Portable Workspace ZIP Export (F12)."""

import io
import json
import os
import zipfile
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_be08.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    os.environ["LOCAL_STORAGE_DIR"] = str(tmp_path / "storage")
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app
    from app.worker.hub import processing_hub

    processing_hub.clear_history()
    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def _heuristic_adapter():
    from app.infrastructure.ai import HeuristicAiEngine

    return HeuristicAiEngine()


def test_global_hybrid_search_and_all_five_filters(client, monkeypatch):
    from app.services import search_service

    monkeypatch.setattr(search_service, "get_ai_adapter", _heuristic_adapter)

    # Keyword + semantic search for Dijkstra
    res = client.get("/api/v1/search?q=Dijkstra")
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 1
    assert any(r["workspaceId"] == "algo" and r["kind"] == "question" for r in items)
    assert any(r["workspaceId"] == "algo" and r["kind"] == "insight" for r in items)

    # Scoped by workspace & topic
    res_scoped = client.get("/api/v1/search?q=sort&workspace=algo&topic=Sorting")
    assert res_scoped.status_code == 200
    scoped = res_scoped.json()
    assert len(scoped) >= 1
    assert all(r["workspaceId"] == "algo" and r["topic"] == "Sorting" for r in scoped)

    # Filter-only without q
    res_filter_only = client.get(
        "/api/v1/search?course=Algorithms&year=2024&lecturer=Dr.%20Lecturer%20B"
    )
    assert res_filter_only.status_code == 200
    filtered = res_filter_only.json()
    assert len(filtered) >= 1
    assert any("Dijkstra" in r["text"] for r in filtered)

    # Empty q and no filters -> []
    empty_res = client.get("/api/v1/search")
    assert empty_res.status_code == 200
    assert empty_res.json() == []

    # Invalid year -> 422
    assert client.get("/api/v1/search?year=invalid").status_code == 422


def test_workspace_zip_export_single_and_all_with_originals(client, tmp_path):
    from app.worker.hub import processing_hub

    processing_hub.clear_history()

    # POST /workspaces/algo/export -> 202 Accepted
    post_res = client.post("/api/v1/workspaces/algo/export")
    assert post_res.status_code == 202
    job = post_res.json()
    job_id = job["jobId"]
    assert job["status"] == "completed"
    assert job["downloadUrl"] == f"/api/v1/workspaces/algo/export/{job_id}"

    events = processing_hub.get_recent_events("algo")
    assert any(e["event"] == "ExportReady" for e in events)

    # GET /workspaces/algo/export/{jobId} -> valid ZIP archive
    dl_res = client.get(job["downloadUrl"])
    assert dl_res.status_code == 200
    assert "application/zip" in dl_res.headers["content-type"]

    with zipfile.ZipFile(io.BytesIO(dl_res.content)) as zf:
        names = set(zf.namelist())
        assert "README.md" in names
        assert "workspaces/algo/metadata.json" in names
        assert "workspaces/algo/extracted_questions.json" in names
        assert "workspaces/algo/insights.json" in names
        assert "workspaces/algo/practice_set.json" in names
        meta = json.loads(zf.read("workspaces/algo/metadata.json").decode("utf-8"))
        assert meta["id"] == "algo"
        assert isinstance(json.loads(zf.read("workspaces/algo/extracted_questions.json")), list)
        assert isinstance(json.loads(zf.read("workspaces/algo/insights.json")), dict)
        assert isinstance(json.loads(zf.read("workspaces/algo/practice_set.json")), list)

    # GET /workspaces/all/export/download -> valid multi-workspace ZIP
    all_res = client.get("/api/v1/workspaces/all/export/download")
    assert all_res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(all_res.content)) as zf:
        names = set(zf.namelist())
        assert "workspaces/algo/metadata.json" in names
        assert "workspaces/db/metadata.json" in names

    # Error & isolation cases
    assert client.post("/api/v1/workspaces/does-not-exist/export").status_code == 404
    assert client.get("/api/v1/workspaces/algo/export/job-missing").status_code == 404
    assert client.get(f"/api/v1/workspaces/db/export/{job_id}").status_code == 404

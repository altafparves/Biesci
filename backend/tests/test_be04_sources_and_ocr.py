"""Tests for BE-04: Multi-Format Batch Source Upload, Supabase Storage Adapter & OCR Pipeline."""

import io
import os
from PIL import Image, ImageDraw
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from app.infrastructure.db.models import QuestionModel


def _make_valid_png_bytes() -> bytes:
    img = Image.new("RGB", (320, 240), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    for x in range(10, 300, 18):
        draw.rectangle([x, 20, x + 8, 220], fill=(20, 20, 20))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_blurry_flat_png_bytes() -> bytes:
    img = Image.new("RGB", (200, 200), color=(128, 128, 128))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_be04.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("LLM_PROVIDER", "heuristic")
    from app.config import get_settings
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app

    get_settings.cache_clear()
    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()


def test_unsupported_extension_rejected_with_400(client):
    res = client.post(
        "/api/v1/workspaces/algo/sources",
        files=[("files", ("notes.docx", b"not-an-exam", "application/octet-stream"))],
    )
    assert res.status_code == 400
    assert "Unsupported file format" in res.json()["detail"]


def test_batch_upload_isolates_blurry_file_and_persists_questions_with_embeddings(client):
    pdf_text = (
        b"Question 1: Compare the worst-case time complexity of Merge Sort and Quick Sort.\n"
        b"Question 2: Explain how Dijkstra's algorithm computes shortest paths in a weighted graph."
    )
    valid_png = _make_valid_png_bytes()
    flat_png = _make_blurry_flat_png_bytes()

    res = client.post(
        "/api/v1/workspaces/algo/sources",
        files=[
            ("files", ("Final_2025_Batch.pdf", pdf_text, "application/pdf")),
            ("files", ("Midterm_2024_Valid.png", valid_png, "image/png")),
            ("files", ("Quiz_2023_Blurry.png", flat_png, "image/png")),
        ],
    )
    assert res.status_code == 202
    payload = res.json()
    assert payload["jobId"]
    assert payload["uploadedCount"] == 3
    # The request returns before OCR: every file is "processing" in the response...
    assert payload["processingCount"] == 3
    assert {f["status"] for f in payload["files"]} == {"processing"}

    # ...and the background job (run by TestClient before it returns) finishes them.
    listing = client.get("/api/v1/workspaces/algo/sources").json()
    files_by_name = {f["name"]: f for f in listing["files"] if f["name"] in {f2["name"] for f2 in payload["files"]}}
    assert files_by_name["Final_2025_Batch.pdf"]["status"] in ("done", "needs_review")
    assert files_by_name["Midterm_2024_Valid.png"]["status"] in ("done", "needs_review")
    assert files_by_name["Quiz_2023_Blurry.png"]["status"] == "failed"
    assert files_by_name["Quiz_2023_Blurry.png"]["errorReason"] == "Image too blurry"
    assert listing["summary"]["processing"] == 0
    from app.worker.queue import job_queue

    done = job_queue.get_job(payload["jobId"])
    assert done.status == "completed"
    assert done.result_payload["succeededCount"] == 2
    assert done.result_payload["failedCount"] == 1

    # Verify extracted questions have persisted embeddings on QuestionModel
    pdf_sid = files_by_name["Final_2025_Batch.pdf"]["id"]
    from app.infrastructure.db.session import get_engine

    with Session(get_engine()) as session:
        qs = session.exec(
            select(QuestionModel).where(QuestionModel.source_file_id == pdf_sid)
        ).all()
        assert len(qs) == 2
        assert all(q.embedding and len(q.embedding) > 0 for q in qs)


def test_list_status_patch_retry_and_delete_sources(client):
    # List year-grouped sources
    list_res = client.get("/api/v1/workspaces/algo/sources")
    assert list_res.status_code == 200
    listed = list_res.json()
    assert listed["summary"]["total"] == 12
    assert listed["summary"]["failed"] == 1
    assert 2025 in listed["years"]
    assert "2025" in listed["byYear"]

    # Status polling
    st_res = client.get("/api/v1/workspaces/algo/sources/f5/status")
    assert st_res.status_code == 200
    assert st_res.json()["status"] == "failed"
    assert st_res.json()["errorReason"] == "Image too blurry"

    # Retry failed seeded file f5 (Quiz_2023.heic)
    retry_res = client.post("/api/v1/workspaces/algo/sources/f5/retry")
    assert retry_res.status_code == 200
    assert retry_res.json()["status"] in ("done", "needs_review")

    # Inline metadata override
    patch_res = client.patch(
        "/api/v1/workspaces/algo/sources/f1",
        json={"year": 2026, "examType": "Midterm", "lecturer": "Dr. Lecturer B"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["year"] == 2026
    assert patch_res.json()["meta"] == "Midterm · Dr. Lecturer B"

    # Delete source
    del_res = client.delete("/api/v1/workspaces/algo/sources/f12")
    assert del_res.status_code == 204
    missing = client.get("/api/v1/workspaces/algo/sources/f12/status")
    assert missing.status_code == 404


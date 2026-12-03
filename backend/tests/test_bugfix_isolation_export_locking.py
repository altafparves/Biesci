"""Regression tests for #38/#44 (ZIP export), #43/#47 (user isolation) and #49 (SQLite locking)."""

import io
import os
import zipfile
import pytest
from fastapi.testclient import TestClient

PDF_BYTES = b"%PDF-1.4 Question one explain merge sort complexity analysis carefully"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_bugfix.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    os.environ["LOCAL_STORAGE_DIR"] = str(tmp_path / "storage")
    from app.infrastructure.ai import HeuristicAiEngine
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.infrastructure.storage import get_file_storage
    from app.main import create_app

    monkeypatch.setattr(get_file_storage(), "_local_root", tmp_path / "files")
    monkeypatch.setattr(get_file_storage(), "_get_supabase", lambda: None)
    monkeypatch.setattr(
        "app.services.ingestion_service.get_ai_adapter", lambda: HeuristicAiEngine()
    )
    reset_engine_for_tests(f"sqlite:///{db_file}")
    with TestClient(create_app()) as test_client:
        yield test_client


def _register(client, email):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password12345", "fullName": "Student"},
    )
    assert res.status_code == 201
    # ZIP export is a paid feature, so these isolation tests run as Ace users.
    from sqlmodel import Session, select
    from app.infrastructure.db.models import UserModel
    from app.infrastructure.db.session import get_engine

    with Session(get_engine()) as session:
        user = session.exec(select(UserModel).where(UserModel.email == email)).one()
        user.plan = "ace"
        session.add(user)
        session.commit()
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def _upload(client, workspace_id, headers=None):
    return client.post(
        f"/api/v1/workspaces/{workspace_id}/sources",
        files=[("files", ("Final_2025.pdf", PDF_BYTES, "application/pdf"))],
        headers=headers or {},
    )


def test_export_includes_uploaded_originals(client):
    assert _upload(client, "algo").status_code == 202
    for target in ("algo", "all"):
        res = client.get(f"/api/v1/workspaces/{target}/export/download")
        assert res.status_code == 200
        with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
            assert zf.read("workspaces/algo/originals/Final_2025.pdf") == PDF_BYTES


def test_users_only_see_their_own_data(client):
    alice = _register(client, "alice@ugm.ac.id")
    bob = _register(client, "bob@ugm.ac.id")
    assert client.get("/api/v1/workspaces", headers=alice).json() == []

    created = client.post("/api/v1/workspaces", json={"name": "Secret Course"}, headers=alice)
    ws_id = created.json()["id"]
    assert [w["id"] for w in client.get("/api/v1/workspaces", headers=alice).json()] == [ws_id]
    assert ws_id not in [w["id"] for w in client.get("/api/v1/workspaces").json()]

    base = f"/api/v1/workspaces/{ws_id}"
    for other in (bob, {}):
        assert client.get(base, headers=other).status_code == 404
        assert client.patch(base, json={"name": "x"}, headers=other).status_code == 404
        assert client.delete(base, headers=other).status_code == 404
        assert _upload(client, ws_id, other).status_code == 404
        for path in ("sources", "questions", "practice-sets", "exam-context", "insights/topic-map"):
            assert client.get(f"{base}/{path}", headers=other).status_code == 404, path
        assert client.get(f"{base}/export/download", headers=other).status_code == 404

    assert client.get("/api/v1/search?q=Secret&course=Secret", headers=bob).json() == []
    assert client.get("/api/v1/search?q=sort", headers=bob).json() == []

    job = client.post("/api/v1/workspaces/all/export", headers=alice).json()
    assert client.get(job["downloadUrl"], headers=alice).status_code == 200
    assert client.get(job["downloadUrl"], headers=bob).status_code == 404
    bob_zip = client.get("/api/v1/workspaces/all/export/download", headers=bob)
    with zipfile.ZipFile(io.BytesIO(bob_zip.content)) as zf:
        assert zf.namelist() == ["README.md"]


def test_anonymous_cannot_delete_and_bridged_account_rejects_any_password(client):
    assert client.delete("/api/v1/users/me").status_code == 401

    from sqlmodel import Session
    from app.infrastructure.db.models import UserModel
    from app.infrastructure.db.session import get_engine

    with Session(get_engine()) as session:
        session.add(UserModel(id="bridged", email="bridged@ugm.ac.id", password_hash=""))
        session.commit()
    res = client.post(
        "/api/v1/auth/login", json={"email": "bridged@ugm.ac.id", "password": "anything123"}
    )
    assert res.status_code == 401


def test_other_requests_can_write_while_ai_calls_run(client, monkeypatch):
    from app.infrastructure.ai import HeuristicAiEngine
    from app.infrastructure.db.session import get_engine

    writes: list[bool] = []

    class WritingDuringAi(HeuristicAiEngine):
        async def classify_question_tags(self, **kwargs):
            # A second connection with no patience: it fails at once if the upload holds the lock.
            with get_engine().connect() as conn:
                conn.exec_driver_sql("PRAGMA busy_timeout=0")
                try:
                    conn.exec_driver_sql("UPDATE workspaces SET name = name WHERE id = 'db'")
                    conn.commit()
                    writes.append(True)
                finally:
                    conn.exec_driver_sql("PRAGMA busy_timeout=30000")
            return await super().classify_question_tags(**kwargs)

    monkeypatch.setattr("app.services.ingestion_service.get_ai_adapter", lambda: WritingDuringAi())
    res = _upload(client, "algo")
    assert res.status_code == 202
    from app.worker.queue import job_queue

    assert job_queue.get_job(res.json()["jobId"]).result_payload["succeededCount"] == 1
    assert writes

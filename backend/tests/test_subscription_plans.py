"""Subscription plan entitlements: GET /plans, plan on /users/me, and server-side limit checks."""

import os
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

PDF_BYTES = b"%PDF-1.4 Question one explain merge sort complexity analysis carefully"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_plans.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    os.environ["LOCAL_STORAGE_DIR"] = str(tmp_path / "storage")
    from app.infrastructure.ai import HeuristicAiEngine
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.infrastructure.storage import get_file_storage
    from app.main import create_app

    monkeypatch.setattr(get_file_storage(), "_local_root", tmp_path / "files")
    monkeypatch.setattr(get_file_storage(), "_get_supabase", lambda: None)
    monkeypatch.setattr("app.services.ingestion_service.get_ai_adapter", lambda: HeuristicAiEngine())
    reset_engine_for_tests(f"sqlite:///{db_file}")
    with TestClient(create_app()) as test_client:
        yield test_client


def _user(client, email, plan=None):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password12345", "fullName": "Student"},
    )
    assert res.status_code == 201
    if plan:
        from app.infrastructure.db.models import UserModel
        from app.infrastructure.db.session import get_engine

        with Session(get_engine()) as session:
            u = session.exec(select(UserModel).where(UserModel.email == email)).one()
            u.plan = plan
            session.add(u)
            session.commit()
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def _assert_upgrade(res, feature, required):
    assert res.status_code == 402, res.text
    detail = res.json()["detail"]
    assert detail["code"] == "upgrade_required"
    assert detail["feature"] == feature
    assert detail["requiredPlan"] == required
    assert detail["message"]


def _ws(client, h, name):
    return client.post("/api/v1/workspaces", json={"name": name, "fileNames": []}, headers=h)


def test_plans_endpoint_is_public_and_matches_config(client):
    res = client.get("/api/v1/plans")
    assert res.status_code == 200
    plans = res.json()
    assert [p["id"] for p in plans] == ["free", "cram", "ace"]
    assert [p["popular"] for p in plans] == [False, True, False]
    assert plans[1]["price"] == "Rp29k"
    assert plans[0]["features"]["Lecturer Dossier"] is None
    assert plans[2]["features"]["Workspaces"] == "Unlimited"
    assert plans[0]["limits"]["workspaces"] == 2


def test_signup_defaults_to_free_and_demo_user_is_ace(client):
    h = _user(client, "new@example.com")
    assert client.get("/api/v1/users/me", headers=h).json()["plan"] == "free"
    assert client.get("/api/v1/users/me").json()["plan"] == "ace"  # unauthenticated demo user


def test_missing_columns_are_added_to_existing_database(tmp_path):
    from sqlalchemy import create_engine, inspect, text
    from app.infrastructure.db.session import add_missing_columns

    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE users (id VARCHAR PRIMARY KEY, email VARCHAR)"))
        conn.execute(text("CREATE TABLE workspaces (id VARCHAR PRIMARY KEY)"))
        conn.execute(text("INSERT INTO users VALUES ('u1', 'a@b.c')"))
    add_missing_columns(engine)
    add_missing_columns(engine)  # idempotent
    cols = {c["name"] for c in inspect(engine).get_columns("users")}
    assert {"plan", "practice_month", "practice_used"} <= cols
    with engine.begin() as conn:
        assert conn.execute(text("SELECT plan FROM users")).scalar() == "free"


def test_free_workspace_limit(client):
    h = _user(client, "free1@example.com")
    assert _ws(client, h, "Course One").status_code == 201
    assert _ws(client, h, "Course Two").status_code == 201
    _assert_upgrade(_ws(client, h, "Course Three"), "workspaces", "cram")


def test_cram_workspace_limit_is_higher(client):
    h = _user(client, "cram1@example.com", "cram")
    for i in range(6):
        assert _ws(client, h, f"Course {i}").status_code == 201
    _assert_upgrade(_ws(client, h, "Course 7"), "workspaces", "ace")


def test_free_file_limit_per_workspace(client):
    h = _user(client, "free2@example.com")
    ws = _ws(client, h, "Algo Course").json()["id"]
    files = [("files", (f"Final_{2020 + i}.pdf", PDF_BYTES, "application/pdf")) for i in range(5)]
    assert client.post(f"/api/v1/workspaces/{ws}/sources", files=files, headers=h).status_code == 202
    extra = [("files", ("Final_2030.pdf", PDF_BYTES, "application/pdf"))]
    _assert_upgrade(client.post(f"/api/v1/workspaces/{ws}/sources", files=extra, headers=h), "filesPerWorkspace", "cram")


def test_free_locks_dossier_prediction_and_export(client):
    h = _user(client, "free3@example.com")
    ws = _ws(client, h, "Locked Course").json()["id"]
    base = f"/api/v1/workspaces/{ws}"
    _assert_upgrade(client.post(f"{base}/insights/lecturer-dossier/regenerate", headers=h), "lecturerDossier", "cram")
    _assert_upgrade(client.post(f"{base}/insights/exam-prediction/regenerate", headers=h), "examPrediction", "cram")
    _assert_upgrade(client.get(f"{base}/insights/lecturers", headers=h), "lecturerDossier", "cram")
    _assert_upgrade(client.get(f"{base}/insights/predictions", headers=h), "examPrediction", "cram")
    _assert_upgrade(client.get(f"{base}/export/download", headers=h), "zipExport", "cram")
    assert client.post(f"{base}/insights/topic-map/regenerate", headers=h).status_code == 200


def test_cram_allows_one_prediction_per_workspace(client):
    h = _user(client, "cram2@example.com", "cram")
    ws = _ws(client, h, "Cram Course").json()["id"]
    url = f"/api/v1/workspaces/{ws}/insights/exam-prediction/regenerate"
    assert client.post(url, headers=h).status_code == 200
    _assert_upgrade(client.post(url, headers=h), "examPrediction", "ace")
    assert client.get(f"/api/v1/workspaces/{ws}/export/download", headers=h).status_code == 200


def test_ace_is_unrestricted(client):
    h = _user(client, "ace1@example.com", "ace")
    ws = _ws(client, h, "Ace Course").json()["id"]
    url = f"/api/v1/workspaces/{ws}/insights/exam-prediction/regenerate"
    for _ in range(3):
        assert client.post(url, headers=h).status_code == 200
    for i in range(3):
        assert _ws(client, h, f"More {i}").status_code == 201


def test_free_topic_map_limited_to_latest_year(client):
    h = _user(client, "free4@example.com")
    # Demo workspaces belong to the Ace demo user, so check through that account.
    full = client.get("/api/v1/workspaces/algo/insights/topic-map").json()
    assert len(full["years"]) > 1
    # A free user cannot read the demo workspace (404), so exercise the limiter on a promoted copy.
    from app.infrastructure.db.models import UserModel, WorkspaceModel
    from app.infrastructure.db.session import get_engine

    with Session(get_engine()) as session:
        u = session.exec(select(UserModel).where(UserModel.email == "free4@example.com")).one()
        session.get(WorkspaceModel, "algo").user_id = u.id
        session.commit()
    limited = client.get("/api/v1/workspaces/algo/insights/topic-map", headers=h).json()
    assert limited["years"] == [max(full["years"])]
    assert all(set(r["counts"]) <= {str(max(full["years"]))} for r in limited["rows"])


def test_practice_sets_monthly_limit_and_reset(client):
    h = _user(client, "free5@example.com")
    ws = _ws(client, h, "Practice Course").json()["id"]
    url = f"/api/v1/workspaces/{ws}/practice-sets"
    for _ in range(3):
        assert client.post(url, json={"count": 2, "topics": []}, headers=h).status_code == 201
    _assert_upgrade(client.post(url, json={"count": 2, "topics": []}, headers=h), "practiceSets", "cram")

    from app.infrastructure.db.models import UserModel
    from app.infrastructure.db.session import get_engine

    with Session(get_engine()) as session:  # simulate the next month
        u = session.exec(select(UserModel).where(UserModel.email == "free5@example.com")).one()
        u.practice_month = "1999-01"
        session.add(u)
        session.commit()
    assert client.post(url, json={"count": 2, "topics": []}, headers=h).status_code == 201


# --- DEFAULT_SIGNUP_PLAN: the plan new accounts start on (demo/grading week: set to "ace") ---


@pytest.fixture()
def set_signup_plan(monkeypatch):
    from app.config import get_settings

    def _set(value):
        monkeypatch.setenv("DEFAULT_SIGNUP_PLAN", value)
        get_settings.cache_clear()

    yield _set
    monkeypatch.undo()
    get_settings.cache_clear()


def _plan_of(client, h):
    return client.get("/api/v1/users/me", headers=h).json()["plan"]


def test_new_accounts_start_on_free_by_default(client):
    assert _plan_of(client, _user(client, "default@example.com")) == "free"


def test_default_signup_plan_ace_applies_to_new_accounts(client, set_signup_plan):
    set_signup_plan("ace")
    h = _user(client, "ace-signup@example.com")
    assert _plan_of(client, h) == "ace"
    login = client.post("/api/v1/auth/login", json={"email": "ace-signup@example.com", "password": "Password12345"})
    assert login.status_code == 200
    assert login.json()["user"]["plan"] == "ace"
    # Ace really unlocks things: more than the 2 workspaces the Free plan allows.
    for i in range(3):
        assert _ws(client, h, f"Course {i}").status_code in (200, 201)


def test_unknown_default_signup_plan_falls_back_to_free(client, set_signup_plan):
    set_signup_plan("platinum")
    assert _plan_of(client, _user(client, "bogus@example.com")) == "free"


def test_changing_default_signup_plan_does_not_touch_existing_accounts(client, set_signup_plan):
    h = _user(client, "before@example.com")
    set_signup_plan("ace")
    assert _plan_of(client, h) == "free"
    assert _plan_of(client, _user(client, "after@example.com")) == "ace"


def test_default_signup_plan_applies_to_accounts_created_from_a_supabase_token(client, set_signup_plan):
    import jwt
    from app.config import get_settings
    from app.infrastructure.db.session import get_engine
    from app.services.auth_service import resolve_user_from_token

    set_signup_plan("ace")
    token = jwt.encode(
        {"sub": "sb-user-1", "email": "bridge@example.com", "user_metadata": {"full_name": "Bridge"}},
        get_settings().jwt_secret_key,
        algorithm="HS256",
    )
    with Session(get_engine()) as session:
        assert resolve_user_from_token(session, token).plan == "ace"

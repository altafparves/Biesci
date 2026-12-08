"""Tests for BE-02: JWT Authentication, Supabase Auth Bridge & /users/me API."""

import os
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_be02.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    from app.infrastructure.db.session import reset_engine_for_tests
    from app.main import create_app

    reset_engine_for_tests(f"sqlite:///{db_file}")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_register_login_refresh_logout_and_me(client):
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "altaf@ugm.ac.id",
            "password": "StrongPassword123!",
            "fullName": "Altaf Parves Shua Ilham",
            "institution": "DTETI UGM",
        },
    )
    assert reg_res.status_code == 201
    data = reg_res.json()
    assert data["tokenType"] == "bearer"
    assert data["accessToken"]
    assert data["refreshToken"]
    assert data["user"]["email"] == "altaf@ugm.ac.id"
    assert data["user"]["fullName"] == "Altaf Parves Shua Ilham"

    # Duplicate email returns 409
    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "altaf@ugm.ac.id",
            "password": "StrongPassword123!",
            "fullName": "Altaf",
        },
    )
    assert dup_res.status_code == 409

    # Login
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "altaf@ugm.ac.id", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    access_token = tokens["accessToken"]
    refresh_token = tokens["refreshToken"]

    # Wrong password returns 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "altaf@ugm.ac.id", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # /api/v1/auth/me with Bearer token
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "altaf@ugm.ac.id"

    # Refresh token
    ref_res = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": refresh_token},
    )
    assert ref_res.status_code == 200
    assert ref_res.json()["accessToken"]

    # Logout
    out_res = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert out_res.status_code == 204


def test_users_me_get_patch_and_delete_account(client):
    # Without token, falls back seamlessly to seeded demo user for prototype ergonomics
    get_res = client.get("/api/v1/users/me")
    assert get_res.status_code == 200
    assert get_res.json()["email"] == "altaface@mail.com"

    # Passwordless login for demo account is disabled
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "altaface@mail.com", "password": ""},
    )
    assert bad_login.status_code == 401

    # Register dedicated user, create workspace, update profile, then delete account
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student2@ugm.ac.id",
            "password": "Password12345",
            "fullName": "Student Two",
        },
    ).json()
    headers = {"Authorization": f"Bearer {reg['accessToken']}"}

    patch_res = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"fullName": "Updated Student", "institution": "UGM Yogyakarta"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["fullName"] == "Updated Student"
    assert patch_res.json()["institution"] == "UGM Yogyakarta"

    del_res = client.delete("/api/v1/users/me", headers=headers)
    assert del_res.status_code == 204

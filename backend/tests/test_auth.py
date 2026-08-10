"""Authentication + student profile endpoint tests."""

from __future__ import annotations


def test_register_and_login(client):
    resp = client.post(
        "/api/auth/register",
        json={"email": "new@test.campusmate.ai", "password": "abcd1234", "full_name": "Rahul"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "new@test.campusmate.ai"

    login = client.post(
        "/api/auth/login",
        json={"email": "new@test.campusmate.ai", "password": "abcd1234"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]


def test_login_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={"email": "dup@test.campusmate.ai", "password": "abcd1234"},
    )
    resp = client.post(
        "/api/auth/login",
        json={"email": "dup@test.campusmate.ai", "password": "wrongpass1"},
    )
    assert resp.status_code == 401


def test_register_duplicate_email(client):
    client.post(
        "/api/auth/register",
        json={"email": "same@test.campusmate.ai", "password": "abcd1234"},
    )
    resp = client.post(
        "/api/auth/register",
        json={"email": "same@test.campusmate.ai", "password": "abcd1234"},
    )
    assert resp.status_code == 409


def test_weak_password_rejected(client):
    resp = client.post(
        "/api/auth/register",
        json={"email": "weak@test.campusmate.ai", "password": "onlyletters"},
    )
    assert resp.status_code == 422


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401


def test_profile_update(client, auth_headers):
    headers, _ = auth_headers
    resp = client.put(
        "/api/students/me",
        headers=headers,
        json={
            "name": "Rahul",
            "course": "B.Tech CSE",
            "semester": 4,
            "target_role": "Software Engineer",
            "target_companies": ["Amazon", "Google"],
            "skills": ["python", "sql", "dsa"],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Rahul"
    assert data["target_companies"] == ["Amazon", "Google"]

    me = client.get("/api/students/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["course"] == "B.Tech CSE"

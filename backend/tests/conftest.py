"""Shared pytest fixtures.

Environment is configured BEFORE importing the app so the cached Settings
object and the global engine pick up test values:
- DEMO_MODE=true (deterministic offline agent)
- file-based SQLite in a temp dir
- scheduler + Caspian + LLM disabled
"""

from __future__ import annotations

import os
import tempfile

os.environ.setdefault("DEMO_MODE", "true")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("NOTIFICATION_SCHEDULER_ENABLED", "false")
os.environ.setdefault("CASPIAN_API_KEY", "")
os.environ.setdefault("FEATHERLESS_API_KEY", "")
os.environ.setdefault("JWT_SECRET", "test-secret-for-pytest")
os.environ.setdefault(
    "DATABASE_URL",
    f"sqlite:///{os.path.join(tempfile.gettempdir(), 'campusmate_test.db')}",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _reset_schema():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c


_email_counter = 0


@pytest.fixture()
def auth_headers(client):
    """Register a fresh student and return (headers, email)."""
    global _email_counter
    _email_counter += 1
    email = f"student{_email_counter}@test.campusmate.ai"
    password = "pass1234word"
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "full_name": "Test Student"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, email

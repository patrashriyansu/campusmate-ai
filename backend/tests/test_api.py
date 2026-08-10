"""API endpoint tests: chat, tasks, study plans, reminders, analytics, channels."""

from __future__ import annotations


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] in ["ok", "healthy"]
    assert body["demo_mode"] is True


def test_chat_endpoint(client, auth_headers):
    headers, _ = auth_headers
    resp = client.post("/api/chat", headers=headers, json={"message": "hi"})
    assert resp.status_code == 200
    assert resp.json()["reply"]

    resp = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "Add task: complete DBMS assignment by Tuesday"},
    )
    assert resp.status_code == 200
    assert "DBMS assignment" in resp.json()["reply"]

    history = client.get("/api/chat/history", headers=headers)
    assert history.status_code == 200
    assert history.json()["total"] >= 2


def test_tasks_crud(client, auth_headers):
    headers, _ = auth_headers

    created = client.post(
        "/api/tasks", headers=headers, json={"title": "Finish DSA sheet", "priority": "high"}
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    listed = client.get("/api/tasks", headers=headers)
    assert any(t["id"] == task_id for t in listed.json())

    updated = client.put(
        f"/api/tasks/{task_id}", headers=headers, json={"status": "completed"}
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "completed"

    deleted = client.delete(f"/api/tasks/{task_id}", headers=headers)
    assert deleted.status_code == 204


def test_study_plan_create(client, auth_headers):
    headers, _ = auth_headers
    resp = client.post(
        "/api/study-plans",
        headers=headers,
        json={"subjects": ["DSA", "DBMS"], "daily_hours": 3},
    )
    assert resp.status_code == 201
    plan = resp.json()
    assert plan["plan"]["days"]

    listed = client.get("/api/study-plans", headers=headers)
    assert len(listed.json()) >= 1

    plan_id = plan["id"]
    updated = client.put(
        f"/api/study-plans/{plan_id}",
        headers=headers,
        json={"title": "Updated Master Study Plan", "goal": "Ace all semester exams"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated Master Study Plan"
    assert updated.json()["goal"] == "Ace all semester exams"


def test_reminders_create(client, auth_headers):
    headers, _ = auth_headers
    resp = client.post(
        "/api/reminders",
        headers=headers,
        json={
            "message": "practice trees",
            "scheduled_at": "2099-01-01T08:00:00",
            "channel": "telegram",
            "priority": "high",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "scheduled"

    listed = client.get("/api/reminders", headers=headers)
    assert len(listed.json()) == 1


def test_analytics_and_channels(client, auth_headers):
    headers, _ = auth_headers
    client.post("/api/chat", headers=headers, json={"message": "hello"})
    analytics = client.get("/api/analytics", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_messages"] >= 1

    channels = client.get("/api/channels", headers=headers)
    assert channels.status_code == 200
    names = [c["channel"] for c in channels.json()["channels"]]
    assert "telegram" in names and "discord" in names and "email" in names


def test_unauthorized_access(client):
    assert client.get("/api/tasks").status_code == 401
    assert client.post("/api/chat", json={"message": "hi"}).status_code == 401

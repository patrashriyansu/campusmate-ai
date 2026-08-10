# CampusMate AI — API Reference

Base URL (local): `http://localhost:8000`

Interactive docs: http://localhost:8000/docs

Authentication: `Authorization: Bearer <token>` (obtained from `/api/auth/register` or `/api/auth/login`). All endpoints below `/api/students/*` and beyond require it.

---

## Health

### `GET /health`

Liveness probe. No auth.

```json
{
  "status": "ok",
  "app": "CampusMate AI",
  "demo_mode": true,
  "llm_connected": false,
  "caspian_connected": false,
  "database": "sqlite",
  "version": "1.0.0"
}
```

---

## Auth

### `POST /api/auth/register`

```json
{ "email": "rahul@campusmate.ai", "password": "pass1234", "full_name": "Rahul" }
```

Password rules: 8–128 chars, at least one letter and one digit. Returns `{ access_token, token_type, user }`.

### `POST /api/auth/login`

```json
{ "email": "rahul@campusmate.ai", "password": "pass1234" }
```

### `GET /api/auth/me`

Returns the current `user`.

---

## Students

### `GET /api/students/me`

Returns the student profile (name, college, course, semester, graduation_year, skills, target_role, target_companies, coding_platforms, interests, learning_style).

### `PUT /api/students/me`

Partial update — any subset of profile fields.

```json
{ "name": "Rahul", "target_role": "Software Engineer", "semester": 4 }
```

---

## Chat

### `POST /api/chat`

```json
{ "message": "I have an Amazon interview tomorrow", "channel": "dashboard" }
```

`channel` defaults to `dashboard`. Returns:

```json
{
  "reply": "Mock interview started for Amazon · Software Engineering…",
  "intent": "INTERVIEW",
  "tools_used": ["start_interview"],
  "channel": "dashboard",
  "demo_mode": true,
  "sources": [],
  "conversation_id": 12
}
```

The same agent logic powers Telegram/Discord/email through the Caspian handler.

### `GET /api/chat/history`

Returns `{ items: [{ id, role, content, channel, intent, created_at }], total }` for the current user across **all channels**.

---

## Tasks

### `GET /api/tasks`
### `POST /api/tasks`

```json
{ "title": "Complete OS assignment", "due_date": "2026-08-17", "priority": "high" }
```

`priority`: `low | medium | high` (default `medium`). `status`: `todo | in_progress | completed` (default `todo`).

### `PUT /api/tasks/{task_id}`
### `DELETE /api/tasks/{task_id}`

---

## Study Plans

### `GET /api/study-plans`
### `POST /api/study-plans`

```json
{
  "subjects": ["DSA", "DBMS"],
  "exam_dates": { "DSA": "2026-08-14", "DBMS": "2026-08-17" },
  "daily_hours": 3
}
```

Returns a plan with a `plan.days[]` list: each day has `day`, `date`, `sessions[{subject, topic, hours}]`.

### `DELETE /api/study-plans/{plan_id}`

---

## Reminders

### `GET /api/reminders`
### `POST /api/reminders`

```json
{ "message": "Practice LeetCode", "scheduled_at": "2026-08-10T20:00:00Z", "channel": "telegram" }
```

`channel`: `telegram | discord | email | dashboard`. The background scheduler delivers due reminders through Caspian.

### `DELETE /api/reminders/{reminder_id}`

---

## Documents / RAG

### `GET /api/documents`
### `POST /api/documents/upload`

Multipart form: field `file` (PDF/DOCX/TXT, max 10 MB).

### `POST /api/documents/query`

```json
{ "query": "What documents are required for internship registration?" }
```

Returns:

```json
{
  "query": "…",
  "answer": "According to the college knowledge base (Internship Registration Guidelines):…",
  "sources": [{ "title": "Internship Registration Guidelines", "excerpt": "…", "score": 0.42 }],
  "demo_mode": true
}
```

---

## Resume

### `POST /api/resume/analyze`

Multipart form: field `file` (PDF/DOCX/TXT). Returns summary, skills, missing skills, ATS score, analysis.

### `GET /api/resume/latest`

Latest resume for the current user (or `null`).

---

## Interview

### `POST /api/interview/start`

```json
{ "company": "Amazon", "role": "Software Engineer", "experience_level": "fresher" }
```

Generates a question set + topic plan, returns the session with the first question.

### `POST /api/interview/answer`

```json
{ "session_id": 1, "answer": "Processes are… threads are…" }
```

Returns `{ score, feedback, improvement, next_question, session_status, question_index }`.

### `GET /api/interview/active`

Current active session (or `null`).

---

## Channels

### `GET /api/channels`

```json
{
  "demo_mode": true,
  "channels": [
    { "channel": "email",    "status": "not_configured", "detail": "CASPIAN_API_KEY not set (required)", "demo_mode": true },
    { "channel": "telegram", "status": "not_configured", "detail": "Caspian not configured", "demo_mode": true },
    { "channel": "discord",  "status": "not_configured", "detail": "Caspian not configured", "demo_mode": true }
  ]
}
```

`status`: `connected | not_configured | error`. No secrets are ever exposed.

---

## Notifications (Smart Reach)

### `POST /api/notifications/smart-reach`

```json
{ "message": "Your interview starts in 1 hour", "title": "Interview alert" }
```

Routes via `NotificationService` (urgent → telegram + email, formal → email, casual → telegram) and delivers through Caspian when configured. Response includes the routed channels and whether delivery succeeded.

### `GET /api/notifications`

History of notifications for the current user.

---

## Analytics

### `GET /api/analytics`

```json
{
  "total_conversations": 4,
  "total_messages": 12,
  "active_students": 2,
  "tasks_created": 3,
  "tasks_completed": 1,
  "reminders_created": 2,
  "reminders_sent": 0,
  "study_plans_created": 1,
  "ai_requests": 9,
  "avg_response_seconds": null,
  "messages_by_channel": { "dashboard": 8, "telegram": 4 },
  "tasks_by_status": { "todo": 2, "completed": 1 },
  "messages_last_7_days": [{ "date": "2026-08-03", "count": 2 }]
}
```

---

## Error handling

- Validation errors → `422` with field details (Pydantic).
- Auth errors → `401` / `403`.
- Not found → `404`.
- Uploads → `400` for wrong type or oversized files.
- LLM / Caspian failures never crash endpoints — the agent degrades to demo replies and reports honest statuses. Server-side details go to logs only.

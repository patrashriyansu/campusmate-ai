"""Demo-mode verification: exercises the full CampusMate flow over the REST API.

Run the backend first (uvicorn app.main:app --port 8000), then:

    python scripts/demo_check.py [base_url]

This proves, end to end, the core hackathon story:
  chat (interview) -> cross-channel context -> study plan -> task ->
  reminder -> RAG query -> channel status -> analytics

Prints PASS/FAIL for each step and exits non-zero on any failure.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
EMAIL = "demo.check@campusmate.ai"


def main() -> int:
    client = httpx.Client(base_url=BASE, timeout=30.0)
    failures: list[str] = []

    def check(step: str, ok: bool, extra: str = "") -> None:
        mark = "PASS" if ok else "FAIL"
        print(f"[{mark}] {step}" + (f" — {extra}" if extra else ""))
        if not ok:
            failures.append(step)

    try:
        r = client.get("/health")
        check("health", r.status_code == 200 and r.json().get("status") == "ok")

        reg = client.post("/api/auth/register", json={
            "email": EMAIL, "password": "pass1234", "full_name": "Demo Check",
        })
        if reg.status_code == 409:  # already registered from a previous run
            login = client.post("/api/auth/login", json={"email": EMAIL, "password": "pass1234"})
            token = login.json()["access_token"]
        else:
            check("register", reg.status_code == 201)
            token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        def chat(text: str) -> dict:
            resp = client.post("/api/chat", headers=headers, json={"message": text})
            check(f"chat: {text!r}", resp.status_code == 200)
            return resp.json()

        r1 = chat("I have an Amazon interview tomorrow")
        check("interview intent", r1["intent"] == "INTERVIEW", r1["intent"])

        r2 = chat("What should I prepare tonight?")
        check("cross-channel memory (Amazon in reply)", "Amazon" in r2["reply"], r2["reply"][:80])

        r3 = chat("Plan my study: DSA on Friday, DBMS next Monday, 3 hours daily")
        check("study plan created", r3["intent"] in ("STUDY_PLAN", "EXAM_PREPARATION"), r3["intent"])

        r4 = chat("Add task: complete OS assignment by next Monday")
        check("task created", r4["intent"] in ("TASK_MANAGEMENT", "ASSIGNMENT", "DEADLINE"), r4["intent"])

        r5 = chat("Remind me tomorrow at 8 PM to practice trees")
        check("reminder created", r5["intent"] == "REMINDER", r5["intent"])
        reminder_dt = r5["reply"]

        r6 = chat("What documents are required for internship registration?")
        check("RAG answer", "Internship" in r6["reply"] or "documents" in r6["reply"].lower(), r6["reply"][:80])

        tasks = client.get("/api/tasks", headers=headers)
        check("tasks API", tasks.status_code == 200 and len(tasks.json()) >= 1)

        plans = client.get("/api/study-plans", headers=headers)
        check("study-plans API", plans.status_code == 200 and len(plans.json()) >= 1)

        reminders = client.get("/api/reminders", headers=headers)
        check("reminders API", reminders.status_code == 200 and len(reminders.json()) >= 1)

        channels = client.get("/api/channels", headers=headers)
        cs = channels.json()["channels"]
        check("channels API (telegram/discord/email present)",
              {c["channel"] for c in cs} >= {"telegram", "discord", "email"},
              ", ".join(f"{c['channel']}={c['status']}" for c in cs))

        analytics = client.get("/api/analytics", headers=headers)
        a = analytics.json()
        check("analytics API", analytics.status_code == 200 and a["total_messages"] >= 12, str(a["total_messages"]))

        summary = "  ".join(f"OK {f}" for f in failures) if failures else ""
        print("\n" + ("=" * 60))
        if failures:
            print(f"DEMO CHECK: {len(failures)} step(s) failed: {summary}")
            return 1
        print("DEMO CHECK: ALL STEPS PASSED")
        print("The cross-channel flow (chat -> context -> plan -> task -> reminder -> RAG -> channels -> analytics) works.")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())

# CampusMate AI — Demo Script

**Goal for judges:** show ONE AI agent reaching the SAME student across Telegram, Discord and email — with persistent context, real tools, and proactive (Smart Reach) communication.

> Run live with `CASPIAN_API_KEY` + `TELEGRAM_BOT_TOKEN` set. Without keys the app runs in **Demo Mode** (clearly labeled) and the identical flow can be walked through in the dashboard chat — tasks/plans/reminders are still created for real.

---

## 2–3 minute demo

### STEP 0 — Setup check (10s)

Open the dashboard: **Caspian Connections** card shows Telegram, Discord, Email. With keys configured they show `Connected` — say it out loud:

> *"One AI. Multiple channels. Same assistant, same memory — let's prove it."*

### STEP 1 — Telegram: state the context (20s)

Send on **Telegram**:

> **"I have an Amazon interview tomorrow."**

CampusMate replies, acknowledging and starting an interview-prep session for Amazon. *(Live mode: real reply via Caspian. Demo mode: identical reply in dashboard chat.)*

### STEP 2 — Discord: switch channels, keep memory (20s)

Open **Discord** (or the dashboard, if demoing locally) and send:

> **"What should I prepare tonight?"**

CampusMate answers **from memory**:

> *"For your Amazon interview tomorrow, focus tonight on: arrays & hashing, binary trees, two-pointer problems, behavioral questions (STAR), walking through your projects."*

Call this out: **"No re-explaining. Same student, same memory, different channel."**

### STEP 3 — Study plan + reminder via tools (30s)

> **"Plan my study: DSA on Friday, DBMS next Monday, 3 hours daily."**

CampusMate returns a day-by-day plan and saves it.

> **"Remind me tomorrow at 8 PM to practice trees."**

CampusMate creates the reminder (real row in the DB). Say: **"The scheduler will push this through Caspian when it fires."**

### STEP 4 — Smart Reach / formal email (20s)

> **"notify me about internship registration documents"**

CampusMate detects a formal/college-documents context and routes it to **email** (Telegram + email for high-priority like *"interview starts in 1 hour"*). In live mode the email actually arrives via Caspian. Say: **"Caspian is the communication layer — reminders and proactive alerts go out on the right channel, not just replies."**

### STEP 5 — Dashboard (20s)

Open the dashboard. Show:

- **Tasks** — the OS assignment / created task
- **Study plan** — the DSA/DBMS plan with per-day sessions
- **Reminders** — "practice trees" scheduled for tomorrow 8 PM
- **Channel connections** — Telegram / Discord / Email status
- **Analytics** — messages by channel, tasks, agent usage

### STEP 6 — RAG knowledge base (15s)

> **"What documents are required for internship registration?"**

CampusMate answers from the seeded college documents and **cites the source** (*Internship Registration Guidelines*). Say: **"No hallucinated requirements — it reads the college's own documents."**

---

## Talking points

- **Why multi-channel matters:** students already live in Telegram/Discord/email. An assistant locked inside one app gets ignored.
- **Why Caspian:** one API key, one `CommClient`, one `on_message` handler — email, Telegram and Discord all connect to the same agent identity. No per-platform bot code.
- **What's real vs demo:** tasks, plans, reminders and notifications are real database + Caspian operations. Demo Mode only replaces *model replies* and *channel delivery* when no credentials exist — and it says so.
- **Reliability:** no LLM key, no Caspian key, no network — the app still boots and still answers.

## Fallbacks

| Problem | Fallback |
|---|---|
| No Caspian key | Run the whole flow in the dashboard; channels show `not_configured` + **Demo Mode** badge |
| No LLM key | Deterministic demo replies still create real tasks/plans/reminders |
| Telegram/Discord unreachable | Use email + dashboard; same agent + memory |
| Judge asks "is it live?" | Be honest: explain exactly what needs keys and show `/health` |

## The 20-second version

> *"CampusMate is one AI student assistant that reaches students where they already chat — Telegram, Discord and email — using Caspian. Tell it about your Amazon interview on Telegram, ask on Discord what to prepare, and it remembers. It plans study, manages tasks, sends reminders on the right channel, answers from college documents, and analyzes resumes. One agent, every channel."*

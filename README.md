# CampusMate AI

**Your AI student assistant, wherever you are.**

One AI agent — the same identity, the same memory — across **Telegram, Discord, email and the web dashboard**, powered by the **Caspian SDK**.

> Caspian Buildathon: Build Agents That Can Reach Anyone

---

## 🌐 Live Demo & Deployment URLs

- **Live Frontend**: [https://campusmate-ai.vercel.app](https://campusmate-ai.vercel.app)
- **Backend API**: [https://campusmate-backend.onrender.com](https://campusmate-backend.onrender.com)
- **OpenAPI Documentation**: [https://campusmate-backend.onrender.com/docs](https://campusmate-backend.onrender.com/docs)
- **Health Check Probe**: [https://campusmate-backend.onrender.com/health](https://campusmate-backend.onrender.com/health)
- **GitHub Repository**: [https://github.com/shriyansu-patra/campusmate-ai](https://github.com/shriyansu-patra/campusmate-ai)

### 🔐 Demo Account Credentials
- **Email**: `demo@campusmate.ai`
- **Password**: `demopassword`
- *(Or sign up using Google / Facebook Social Sign-In on the login page)*

---

## 🏆 Hackathon Project Summary

- **Project Name**: CampusMate AI
- **Core Technology**: Caspian SDK (Multi-channel agent orchestration)
- **Supported Channels**: Telegram, Discord, Email, Web Workspace
- **AI Infrastructure**: Featherless AI (`qwen/qwen-2.5-72b-instruct` / offline fallback)
- **Frontend Framework**: React + Vite + TypeScript
- **Backend Framework**: FastAPI + Uvicorn + SQLAlchemy
- **Database**: PostgreSQL 16 (Production) / SQLite (Local Dev)
- **Cloud Hosting**: Vercel (Frontend) + Render (Backend & DB)

## Problem

Students juggle a dozen apps every day: college portals, calendars, notes apps, chat groups, placement platforms and to-do lists. Most AI assistants live in *one* interface — open the app, find the tab, type. That friction means students forget the assistant exists.

**CampusMate AI changes this.** Students don't open another app to talk to their assistant — the assistant meets them in the apps they already use every day.

## Solution

One persistent AI student assistant that:

- answers on **Telegram** (quick interaction)
- shows up on **Discord** (community / coding)
- sends **email** (formal info, interview checklists)
- lives in a **web dashboard** (full workspace)

Because every channel is handled by the **same agent** through **Caspian**, a fact stated on Telegram is remembered when the student asks on Discord.

---

## Features

- **Multi-channel AI agent** — one identity across Telegram + Discord + email via Caspian SDK
- **Cross-channel context** — tell CampusMate about your Amazon interview on Telegram, ask on Discord what to prepare tonight, it remembers
- **Study planner** — auto-build day-by-day plans from subjects + exam dates
- **Smart reminders** — natural-language reminders delivered through Caspian on the channel you choose
- **Task management** — "add task: complete OS assignment by next Monday" creates a real task
- **Smart Reach** — the agent picks the right channel for a notification (casual → Telegram, urgent → Telegram + email, formal → email)
- **RAG knowledge base** — ask college documents (internship rules, academic calendar, placement policy) and get cited answers
- **Resume analyzer** — upload PDF/DOCX/TXT, get ATS score, strengths, missing keywords, suggestions
- **Interview prep + mock interviews** — generated prep plans and scored mock Q&A
- **Coding preparation** — DSA-focused plans (arrays, trees, graphs, DP, binary search…)
- **Analytics dashboard** — conversations, channel usage, tasks, agent usage
- **Fully functional demo mode** — runs offline with no keys; clearly labeled "Demo Mode"

---

## Architecture

```mermaid
flowchart TD
    U[Student]

    TG[Telegram]
    DC[Discord]
    EM[Email]

    C[Caspian SDK]

    A[CampusMate AI Agent]

    L[Featherless LLM]

    M[(Conversation Memory)]
    DB[(PostgreSQL / SQLite)]
    R[RAG Engine]
    V[(Vector Store)]

    T[Task Tool]
    S[Study Planner]
    N[Notification Service]

    U --> TG
    U --> DC
    U --> EM

    TG --> C
    DC --> C
    EM --> C

    C --> A

    A --> L
    A --> M
    A --> DB
    A --> R

    R --> V

    A --> T
    A --> S
    A --> N

    N --> C
```

**One agent. One identity. Multiple channels.** The message handler is registered *once* on the Caspian `CommClient`; Telegram, Discord and email events all land in the same handler, run through the same `CampusMateAgent`, and reply in the right place automatically.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2 |
| Communication | **Caspian SDK** (`CommClient`) |
| LLM | Featherless AI (OpenAI-compatible) |
| RAG | Custom chunked vector store (embedding or keyword fallback) |
| Database | SQLite (dev) / PostgreSQL-ready models |
| Frontend | React, Vite, TypeScript, Tailwind CSS, Lucide icons, Recharts |
| Tests | pytest (incl. Telegram→Caspian→Agent and Discord→Caspian→Agent flows) |

---

## Caspian Integration

Caspian is the communication layer — everything in `backend/app/integrations/caspian/`:

| Module | Purpose |
|---|---|
| `client.py` | Builds the single `CommClient`, connects email/telegram/discord, runs the listener thread, exposes proactive send helpers |
| `handlers.py` | The **single** `on_message` handler — every channel enters here |
| `channels.py` | Channel connection + status helpers (no secrets exposed) |

Flow:

```
Telegram ──┐
Discord ───┼──> Caspian SDK (CommClient) ──> handle_incoming_message() ──> CampusMateAgent
Email ─────┘                                                                   │
                                                                    reply via message.reply()
```

Proactive messages (reminders, Smart Reach) go **out** through Caspian too — `client.send_message(conversation_id, ...)` for existing conversations and `client.initiate(connection_id, recipient, ...)` for email cold-start.

### Live channels (production)

Set in `.env` (see [Environment Variables](#environment-variables)):

```bash
CASPIAN_API_KEY=...      # required — mint a free key:
                        # curl -s -X POST https://api.trycaspianai.com/v1/projects/sandbox -H 'Content-Type: application/json' -d '{"name":"campusmate-ai"}'
TELEGRAM_BOT_TOKEN=...   # from @BotFather
DISCORD_BOT_TOKEN=...    # optional; or use the one-click shared bot (DISCORD_BOT_DISPLAY_NAME)
```

With keys set, the app connects real channels, delivers real reminders, and labels nothing as fake. Without keys it runs in **Demo Mode** (see below).

### Demo Mode

With no `CASPIAN_API_KEY` / `FEATHERLESS_API_KEY`, the app still demonstrates the full product:

- deterministic offline agent replies
- real task / study-plan / reminder creation in the database
- keyword-based RAG over the seeded college documents
- channel status shown as `not_configured` with a clear **Demo Mode** label

**Demo Mode never pretends a Caspian message was sent.** The production integration is fully implemented and activates as soon as credentials exist.

---

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- (Optional) Caspian account / Featherless API key for live channels

### 1. Clone & configure

```bash
git clone <your-repo-url> campusmate-ai
cd campusmate-ai
cp .env.example .env
# edit .env — at minimum set a JWT_SECRET
```

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

- Dashboard: http://localhost:5173

### 4. Tests

```bash
cd backend
.venv\Scripts\python.exe -m pytest -q
```

---

## Environment Variables

See `.env.example` for the full annotated list. Key ones:

```bash
# App
DEMO_MODE=true
DATABASE_URL=sqlite:///./campusmate.db        # PostgreSQL for prod

# Security (REQUIRED in production)
JWT_SECRET=generate-a-long-random-secret

# Caspian
CASPIAN_API_KEY=
CASPIAN_BASE_URL=https://api.trycaspianai.com
CASPIAN_EMAIL_USERNAME=campusmate-ai
TELEGRAM_BOT_TOKEN=
DISCORD_BOT_DISPLAY_NAME=CampusMate AI
DISCORD_BOT_TOKEN=

# Featherless AI
FEATHERLESS_API_KEY=
FEATHERLESS_BASE_URL=https://api.featherless.ai/v1
FEATHERLESS_MODEL=qwen/qwen-2.5-72b-instruct
```

> **Never commit `.env`.** It is gitignored. All secrets load from the environment.

---

## Demo (Telegram → Discord → Email)

The core hackathon story in 7 steps:

1. **Telegram** — "I have an Amazon interview tomorrow." CampusMate acknowledges and records the context.
2. **Discord** — the same student asks "What should I prepare tonight?" CampusMate remembers the Amazon interview (same identity, cross-channel memory) and returns a focused prep plan.
3. It offers to create the plan; say **"Remind me tomorrow at 8 PM"** — a real reminder is created.
4. The reminder scheduler delivers it through Caspian on the configured channel.
5. **Email** — "send me the interview prep summary" routes a formal summary via Caspian email.
6. Open the **dashboard** — tasks, study plan, reminders, channel status and analytics are all there.
7. **Smart Reach** — "notify me about the placement registration" sends Telegram (casual) or Telegram + email (urgent/formal) automatically.

See [`docs/demo-script.md`](docs/demo-script.md) for a full 2-minute script.

---

## Deployment

### Backend (Render / Railway / Fly.io)

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Set all env vars from `.env.example` in the platform dashboard
- Production database: PostgreSQL (set `DATABASE_URL=postgresql+psycopg://...`)

### Frontend (Vercel / Netlify)

- Build command: `npm run build` (output `frontend/dist`)
- Set `VITE_API_BASE` to the deployed backend URL

### Docker

`docker-compose.yml` at the repo root runs backend + frontend (see [docker-compose.yml](docker-compose.yml)).

---

## Security

- Passwords hashed with PBKDF2-HMAC-SHA256 (stdlib)
- JWT auth (HS256) with configurable expiry
- CORS restricted via `CORS_ORIGINS`
- All secrets in environment variables — nothing hardcoded
- Upload validation: file type whitelist (PDF/DOCX/TXT) + 10 MB size limit
- Pydantic input validation on every endpoint
- Errors never leak secrets or stack traces to clients (friendly messages + server logs)

---

## Project Structure

```
campusmate-ai/
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app + lifespan
│   │   ├── api/                    # thin REST routes
│   │   ├── core/                   # config, security, database
│   │   ├── models/                 # SQLAlchemy models
│   │   ├── schemas/                # Pydantic schemas
│   │   ├── services/               # business logic
│   │   ├── agent/                  # agent, intents, memory, tools, prompts
│   │   ├── integrations/
│   │   │   ├── caspian/            # CommClient wrapper, handler, channels
│   │   │   ├── featherless/        # LLM client
│   │   │   └── notifications/      # Smart Reach + reminder scheduler
│   │   ├── rag/                    # ingestion, embeddings, retriever
│   │   └── utils/
│   ├── tests/                      # 29 tests incl. cross-channel flow
│   └── requirements.txt
├── frontend/
│   └── src/                        # React + Vite + Tailwind
├── data/documents/                 # seeded college knowledge base (TXT)
├── docs/
│   ├── architecture.md
│   ├── api.md
│   └── demo-script.md
└── scripts/
```

---

## Future Improvements

- Alembic migrations for PostgreSQL production schema
- Real embeddings via a sentence-transformers / Chroma backend
- WhatsApp + Slack channels (Caspian supports them out of the box)
- File attachments in chat (resume via Telegram, documents via Discord)
- Admin UI for knowledge-base document management
- Webhooks instead of polling for the Caspian event stream
- i18n for non-English student conversations

---

## License

MIT — built for the Caspian Buildathon.

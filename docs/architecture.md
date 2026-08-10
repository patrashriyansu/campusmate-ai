# CampusMate AI — Architecture

## High-level flow

```mermaid
flowchart TD
    U[Student]

    TG[Telegram]
    DC[Discord]
    EM[Email]
    W[Web Dashboard]

    C[Caspian SDK CommClient]

    A[CampusMate AI Agent]

    L[Featherless LLM]

    M[(Conversation Memory)]
    DB[(PostgreSQL / SQLite)]
    R[RAG Engine]
    V[(Vector Store)]

    T[Task Tool]
    S[Study Planner]
    N[NotificationService]

    U --> TG
    U --> DC
    U --> EM
    U --> W

    TG --> C
    DC --> C
    EM --> C

    C --> A
    W -->|REST API| A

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

## Design principles

1. **One agent, many channels.** A single `CampusMateAgent.handle_text()` entry point serves the REST chat API *and* every Caspian channel. Telegram, Discord and email messages arrive in the same `on_message` handler, are handled identically, and replied to with `message.reply()` — Caspian routes the reply back to the right place.
2. **Caspian is isolated.** All Caspian code lives in `backend/app/integrations/caspian/`. Nothing else in the app knows about `CommClient` internals. The notification layer uses the gateway wrapper for proactive sends, so reminders and Smart Reach go through Caspian without bypassing it.
3. **Persistence is identity-based, not channel-based.** A `User` owns a `StudentProfile` and a set of `ChannelConnection`s. Each inbound channel contact is mapped to a user (auto-provisioned guest or explicitly linked via `/link email@x.com`). Memory is queried per **user** across **all** channels — that's what makes cross-channel context work.
4. **Tools do real work.** The agent detects intent deterministically (offline-safe), then calls the appropriate tool which writes to the database and reports the actual result. Nothing is faked; if a reminder can't be delivered because there's no Caspian key, the reply says so.
5. **Graceful degradation.** No LLM key → deterministic demo replies. No Caspian key → channels show `not_configured`, reminders stay `scheduled`/`failed` honestly. No network → TF-IDF keyword RAG. The app always boots and always replies.

## Key components

### Agent layer (`backend/app/agent/`)

| Module | Responsibility |
|---|---|
| `agent.py` | `CampusMateAgent.handle_text()` — intent routing, tool dispatch, cross-channel memory injection |
| `intents.py` | Deterministic regex intent classifier (19 intents) |
| `memory.py` | `ConversationMemory` — persist messages, build cross-channel context |
| `tools.py` | Real tools: tasks, reminders, study plans, RAG query, resume, mock interview, Smart Reach, dashboard |
| `prompts.py` | System prompt, profile formatting, help text |

### Integration layer

| Path | Responsibility |
|---|---|
| `integrations/caspian/client.py` | `CaspianGateway` — owns `CommClient`, connects email/telegram/discord, listener thread, `send_message`/`initiate` helpers |
| `integrations/caspian/handlers.py` | Single `on_message` handler; user resolution, `/link` binding, agent dispatch, reply |
| `integrations/caspian/channels.py` | Channel status reporting (used by `/api/channels` + dashboard) |
| `integrations/featherless/llm.py` | OpenAI-compatible chat + embeddings client |
| `integrations/notifications/service.py` | `NotificationService` — Smart Reach routing + reminder delivery through Caspian |
| `integrations/notifications/scheduler.py` | Daemon thread polling due reminders |

### RAG layer (`backend/app/rag/`)

| Module | Responsibility |
|---|---|
| `ingestion.py` | Extract text (PDF/DOCX/TXT), chunk with overlap, dedupe by content hash, store chunks |
| `embeddings.py` | Real embeddings (if configured) or deterministic keyword hashing (demo) |
| `retriever.py` | Cosine-similarity scoring with real vectors, TF-IDF fallback otherwise; returns citations |

## Cross-channel memory (the core demo)

```
Telegram: "I have an Amazon interview tomorrow."
   └─> handle_incoming_message(channel="telegram")
        └─> User resolved (guest or linked)
             └─> agent.handle_text() -> memory.store(user, telegram, "I have an Amazon interview tomorrow")
                  └─> tool_start_interview() -> InterviewSession(company="Amazon") persisted

Discord: "What should I prepare tonight?"
   └─> handle_incoming_message(channel="discord")
        └─> same User (ChannelConnection maps discord contact -> user.id)
             └─> memory.build_context(user_id)  # spans telegram + discord
                  └─> "Amazon interview" found -> focused prep plan reply
```

## Smart Reach (proactive channel selection)

`NotificationService` routes a notification based on content:

| Content signal | Priority | Channels |
|---|---|---|
| interview / urgent / deadline / exam tomorrow | high | `telegram` + `email` |
| documents / checklist / registration / formal | medium | `email` |
| anything else | low | `telegram` |

Delivery is only marked `sent` after Caspian confirms (`send_message` / `initiate` succeed).

## Data model

`users`, `student_profiles`, `channel_connections`, `conversations`, `messages`, `tasks`, `study_plans`, `reminders`, `documents`, `document_chunks`, `resumes`, `interview_sessions`, `notifications`, `analytics_events`.

All column types are SQLite *and* PostgreSQL compatible. SQLite is used for local dev; production swaps `DATABASE_URL` for PostgreSQL with no model changes.

## Deployment topology

```
Browser ──> Frontend (Vercel) ──> Backend API (Render/Railway) ──> PostgreSQL
                                             │
Student ──> Telegram ─┐                     │
Student ──> Discord ──┼─> Caspian Gateway ──┘
Student ──> Email ────┘   (polled by CommClient.listen() in the backend process)
```

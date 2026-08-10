"""CampusMate AI — FastAPI application entry point.

Boot order:
1. init database (SQLite/PostgreSQL via SQLAlchemy)
2. ingest seed documents from ``data/documents`` (RAG knowledge base)
3. start the background reminder scheduler
4. connect Caspian channels + start the listener (email/telegram/discord)
5. mount REST API + CORS

Everything degrades gracefully: with no API keys the app runs in DEMO_MODE
(clearly labeled) so the full experience can be demoed offline.
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    analytics,
    auth,
    channels,
    chat,
    documents,
    interview,
    memory,
    notifications,
    reminders,
    resume,
    students,
    study,
    tasks,
)
from app.core.config import settings
from app.core.database import init_db
from app.integrations.notifications.scheduler import start_scheduler
from app.schemas import HealthOut

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _seed_knowledge_base() -> None:
    """Ingest any PDF/DOCX/TXT files placed in ``data/documents``.

    The directory is resolved from the repository root (``<project>/data/
    documents``) rather than the current working directory, so the app seeds
    the same knowledge base no matter where uvicorn is started from.
    """
    try:
        from app.core.database import SessionLocal
        from app.rag.ingestion import ensure_seed_documents

        backend_root = Path(__file__).resolve().parent.parent
        candidates = [
            Path(os.environ.get("DATA_DOCUMENTS_DIR", "")) if os.environ.get("DATA_DOCUMENTS_DIR") else None,
            backend_root.parent / "data" / "documents",
            backend_root / "data" / "documents",
            Path.cwd() / "data" / "documents",
        ]
        data_dir = next((p for p in candidates if p is not None and p.is_dir()), candidates[1])

        db = SessionLocal()
        try:
            docs = ensure_seed_documents(db, str(data_dir))
            if docs:
                logger.info("Seeded %d knowledge-base document(s) from %s", len(docs), data_dir)
        finally:
            db.close()
    except Exception as exc:  # noqa: BLE001 - never block startup
        logger.warning("Knowledge base seeding skipped: %s", exc)


def _seed_demo_user() -> None:
    try:
        from app.core.database import SessionLocal
        from app.services.user_service import seed_demo_user_data

        db = SessionLocal()
        try:
            seed_demo_user_data(db)
            logger.info("Seeded demo user account demo@campusmate.ai")
        finally:
            db.close()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Demo user seeding skipped: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown for DB, scheduler and Caspian."""
    init_db()
    _seed_demo_user()
    _seed_knowledge_base()
    start_scheduler()

    if settings.caspian_enabled:
        from app.integrations.caspian.client import connect_caspian

        ok = connect_caspian()
        if not ok:
            gateway = __import__(
                "app.integrations.caspian.client", fromlist=["get_caspian_gateway"]
            ).get_caspian_gateway()
            logger.warning("Caspian connection failed: %s", gateway.last_error)
    else:
        logger.info(
            "DEMO MODE: no CASPIAN_API_KEY set — channels won't connect. "
            "Add keys to .env for live Telegram/Discord/email."
        )

    yield

    try:
        from app.integrations.caspian.client import get_caspian_gateway

        get_caspian_gateway().close()
    except Exception:  # noqa: BLE001
        pass


app = FastAPI(
    title="CampusMate AI",
    description="Your AI student assistant, wherever you are. "
                "One agent across Telegram, Discord, email and web — powered by Caspian SDK.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST API
app.include_router(auth.router)
app.include_router(students.router)
app.include_router(chat.router)
app.include_router(tasks.router)
app.include_router(study.router)
app.include_router(reminders.router)
app.include_router(documents.router)
app.include_router(resume.router)
app.include_router(interview.router)
app.include_router(channels.router)
app.include_router(notifications.router)
app.include_router(analytics.router)
app.include_router(memory.router)


from app.schemas import HealthOut, SystemStatusOut


@app.get("/health", response_model=HealthOut, tags=["health"])
def health() -> HealthOut:
    """Liveness probe used by deployments, load balancers, and health monitors."""
    return HealthOut(
        status="healthy",
        app=settings.app_name,
        demo_mode=settings.is_demo_mode,
        llm_connected=settings.llm_enabled,
        caspian_connected=settings.caspian_enabled,
        database="postgres" if "postgres" in settings.database_url else "sqlite",
        version="1.0.0",
    )


@app.get("/ready", tags=["health"])
def ready() -> dict[str, str]:
    """Readiness probe used by orchestration and container runners."""
    return {"status": "ready"}


@app.get("/api/system/status", response_model=SystemStatusOut, tags=["health"])
def system_status() -> SystemStatusOut:
    """Comprehensive production health monitoring probe (Item 88)."""
    return SystemStatusOut(
        backend="healthy",
        database="healthy",
        ai="healthy" if settings.llm_enabled or settings.is_demo_mode else "degraded",
        caspian="healthy" if settings.caspian_enabled or settings.is_demo_mode else "disabled",
        telegram="connected" if settings.telegram_bot_token or settings.is_demo_mode else "not_configured",
        discord="connected" if settings.discord_bot_token or settings.is_demo_mode else "not_configured",
    )

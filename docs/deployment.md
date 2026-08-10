# CampusMate AI — Production Deployment Guide

This guide describes how to deploy **CampusMate AI** in production using Docker Compose, PostgreSQL 16, and Nginx.

---

## 🏗 Architecture Overview

The production architecture consists of three orchestrated services:

```
                  +-------------------------------+
                  |        Client Browser        |
                  +---------------+---------------+
                                  |
                                  v
                  +---------------+---------------+
                  |  Nginx Frontend (Port 5173/80)|
                  +---------------+---------------+
                                  |
                   /api/* & /health proxying
                                  v
                  +---------------+---------------+
                  |   FastAPI Backend (Port 8000) |
                  +---------------+---------------+
                                  |
                         PostgreSQL 16 Engine
                                  v
                  +---------------+---------------+
                  | PostgreSQL Database (Port 5432)|
                  +-------------------------------+
```

1. **Frontend Service**: React + Vite SPA built into static assets and served via Nginx on port `5173` (mapped to container port 80). Re-routes `/api` requests to backend service.
2. **Backend Service**: FastAPI REST application running via Uvicorn/Gunicorn on port `8000`. Handles authentication, student profile, chat, study plans, reminders, document RAG, and multi-channel notification scheduling.
3. **Database Service**: PostgreSQL 16 Alpine container with persistent named volume `pgdata`. Automatically connects with backend SQLAlchemy engine via connection string `postgresql+psycopg://campusmate:campusmate@db:5432/campusmate`.

---

## 🚀 Quick Start Deployment

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) or Docker Engine v24+ with Docker Compose v2+.

### 1. Environment Configuration

Copy `.env.example` to `.env` in the root directory:

```bash
cp .env.example .env
```

Ensure `JWT_SECRET` is set to a 64-character random string:

```ini
JWT_SECRET=bb7224ed0e0cd5114e36a581b7f651458662cbecd14cc4a3d4242fae4b4e5864
```

To enable live integrations, populate your credentials:

- `CASPIAN_API_KEY`: Caspian SDK project key from https://trycaspianai.com
- `TELEGRAM_BOT_TOKEN`: Token from Telegram @BotFather
- `DISCORD_BOT_TOKEN`: Bot token from Discord Developer Portal
- `FEATHERLESS_API_KEY`: API Key from https://featherless.ai

*(If keys are left blank, CampusMate runs smoothly in high-fidelity DEMO_MODE).*

---

### 2. Automated One-Command Deployment

#### On Windows (PowerShell):

```powershell
.\scripts\deploy.ps1
```

#### On Linux / macOS (Bash):

```bash
chmod +x ./scripts/deploy.sh
./scripts/deploy.sh
```

---

### 3. Manual Deployment Commands

Build and launch containers in detached mode:

```bash
docker compose build
docker compose up -d
```

Verify service status and health:

```bash
docker compose ps
curl http://localhost:8000/health
```

Run end-to-end verification check:

```bash
python scripts/demo_check.py http://localhost:8000
```

---

## 🔒 Security Best Practices

1. **Change Default Secrets**: Never use default database passwords or demo JWT secrets in production.
2. **CORS Configuration**: Restrict `CORS_ORIGINS` in `.env` to your production domain name(s).
3. **HTTPS / SSL**: Place a reverse proxy (such as Cloudflare, Traefik, or Caddy) in front of Nginx to handle SSL certificates.

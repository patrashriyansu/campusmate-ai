#!/usr/bin/env bash
# CampusMate AI Production Deployment Script (Linux / macOS)

set -e

echo "=========================================="
echo " CampusMate AI — Production Deployment "
echo "=========================================="

echo -e "\n[1/4] Checking Docker availability..."
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH."
    exit 1
fi

echo -e "\n[2/4] Verifying .env environment file..."
if [ ! -f ".env" ]; then
    echo "No .env found. Copying .env.example -> .env"
    cp .env.example .env
fi

echo -e "\n[3/4] Building and launching containers via Docker Compose..."
docker compose build
docker compose up -d

echo -e "\n[4/4] Verifying stack liveness probe..."
sleep 5

MAX_TRIES=12
SUCCESS=0

for i in $(seq 1 $MAX_TRIES); do
    if curl -s http://localhost:8000/health | grep -q '"status":"ok"'; then
        SUCCESS=1
        echo "  Health check PASSED: Backend is responsive."
        break
    fi
    echo "  Waiting for container services ($i/$MAX_TRIES)..."
    sleep 3
done

if [ $SUCCESS -ne 1 ]; then
    echo "Backend health check did not respond in time. Check logs with 'docker compose logs'."
    exit 1
fi

echo ""
echo "=========================================="
echo " Deployment Complete Successfully! "
echo " Frontend URL: http://localhost:5173"
echo " Backend API:  http://localhost:8000"
echo " OpenAPI Docs: http://localhost:8000/docs"
echo "=========================================="

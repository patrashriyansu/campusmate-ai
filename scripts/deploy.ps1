# CampusMate AI Production Deployment Script (Windows / PowerShell)

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host " CampusMate AI — Production Deployment " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Verify Docker installation
Write-Host "`n[1/4] Checking Docker availability..." -ForegroundColor Yellow
if (-not (Get-Command "docker" -ErrorAction SilentlyContinue)) {
    Write-Error "Docker is not installed or not in PATH. Please install Docker Desktop."
    exit 1
}

# 2. Check environment configuration
Write-Host "[2/4] Verifying .env environment file..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Write-Host "No .env found. Copying .env.example -> .env" -ForegroundColor Gray
    Copy-Item ".env.example" ".env"
}

# 3. Build & launch Docker containers
Write-Host "[3/4] Building and launching containers via Docker Compose..." -ForegroundColor Yellow
docker compose build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

docker compose up -d
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# 4. Health Check Verification
Write-Host "[4/4] Verifying stack liveness probe..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

$MaxTries = 12
$Success = $false

for ($i = 1; $i -le $MaxTries; $i++) {
    try {
        $resp = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -TimeoutSec 3
        if ($resp.status -eq "ok") {
            $Success = $true
            Write-Host "  Health check PASSED: Backend is responsive." -ForegroundColor Green
            Write-Host "  App Name: $($resp.app)" -ForegroundColor Gray
            Write-Host "  Database Engine: $($resp.database)" -ForegroundColor Gray
            Write-Host "  Demo Mode: $($resp.demo_mode)" -ForegroundColor Gray
            break
        }
    } catch {
        Write-Host "  Waiting for container services ($i/$MaxTries)..." -ForegroundColor Gray
        Start-Sleep -Seconds 3
    }
}

if (-not $Success) {
    Write-Host "Backend health check did not respond in time. Check logs with 'docker compose logs'." -ForegroundColor Red
    exit 1
}

Write-Host "`n==========================================" -ForegroundColor Green
Write-Host " Deployment Complete Successfully! " -ForegroundColor Green
Write-Host " Frontend URL: http://localhost:5173" -ForegroundColor Green
Write-Host " Backend API:  http://localhost:8000" -ForegroundColor Green
Write-Host " OpenAPI Docs: http://localhost:8000/docs" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green

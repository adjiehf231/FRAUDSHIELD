<#
.SYNOPSIS
    Start FraudShield local stack (PostgreSQL check + FastAPI :8000 + Next.js :3000).
#>
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Root

Write-Host "[FraudShield] Checking PostgreSQL container..." -ForegroundColor Cyan
$pgRunning = docker ps --filter "name=fraudshield-p2-postgres" --format "{{.Names}}"
if (-not $pgRunning) {
    Write-Host "[FraudShield] Starting fraudshield-p2-postgres..." -ForegroundColor Yellow
    docker start fraudshield-p2-postgres | Out-Null
}
for ($i = 0; $i -lt 15; $i++) {
    docker exec fraudshield-p2-postgres pg_isready -U fs_api_role -d fraudshield_p2 *> $null
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Seconds 1
}

$env:FS_RUNTIME_MODE = "LOCAL"
$env:FS_API_DSN = "postgresql://fs_api_role:fs_local_api_pw_dev@127.0.0.1:5433/fraudshield_p2"
$env:FS_API_JWT_SECRET = "local-g0b-p2-api-jwt-secret-min-32-chars"
$env:FS_BUNDLE_DIR = Join-Path $Root "artifacts\manifests\paysim_xgb_v1"

Write-Host "[FraudShield] Starting FastAPI backend on http://127.0.0.1:8000 (model: paysim-xgb-v1)..." -ForegroundColor Cyan
$apiProc = Start-Process -FilePath "python" `
    -ArgumentList "-m", "uvicorn", "api.index:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
    -WorkingDirectory $Root `
    -PassThru `
    -NoNewWindow

try {
    $ready = $false
    for ($i = 0; $i -lt 20; $i++) {
        try {
            $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 2
            if ($resp.StatusCode -eq 200) {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if (-not $ready) {
        Write-Warning "[FraudShield] FastAPI /health did not respond in 10s, continuing anyway..."
    } else {
        Write-Host "[FraudShield] FastAPI ready! Starting Next.js web app on http://localhost:3000..." -ForegroundColor Green
    }

    npm --prefix apps/web run dev
}
finally {
    if ($apiProc -and -not $apiProc.HasExited) {
        Write-Host "`n[FraudShield] Stopping FastAPI backend..." -ForegroundColor Yellow
        Stop-Process -Id $apiProc.Id -Force -ErrorAction SilentlyContinue
    }
}

<#
.SYNOPSIS
One-command BOPTEST startup for Smart E3mar EXP-16.

.DESCRIPTION
Clones the official BOPTEST repository if needed, maps its REST API to the
port Smart E3mar expects (5000 by default), starts web/worker/provision,
waits until bestest_hydronic_heat_pump is available, updates backend/.env,
and runs EXP-16.

.EXAMPLE
powershell -File scripts\start_boptest.ps1

.EXAMPLE
powershell -File scripts\start_boptest.ps1 -HostPort 8000
#>

param(
    [int]$HostPort = 5000,
    [switch]$SkipExperiment
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "`n==> $Message" -ForegroundColor Cyan
}

$BackendDir = Split-Path -Parent $PSScriptRoot
$WorkspaceDir = Split-Path -Parent $BackendDir
$DownloadedDir = Join-Path $WorkspaceDir "project1_boptest"
$ClonedDir = Join-Path $WorkspaceDir "boptest"
$EnvPath = Join-Path $BackendDir ".env"

Write-Step "Checking Docker"
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker CLI not found. Install Docker Desktop first."
}
try {
    docker info | Out-Null
} catch {
    throw "Docker daemon is not running. Open Docker Desktop, switch to Linux containers, then retry."
}

Write-Step "Locating BOPTEST checkout"
if (Test-Path (Join-Path $DownloadedDir "docker-compose.yml")) {
    $BoptestDir = $DownloadedDir
    Write-Host "Using downloaded BOPTEST folder: $BoptestDir"
} elseif (Test-Path (Join-Path $ClonedDir "docker-compose.yml")) {
    $BoptestDir = $ClonedDir
    Write-Host "Using cloned BOPTEST folder: $BoptestDir"
} else {
    $BoptestDir = $DownloadedDir
    Write-Host "No BOPTEST checkout found; cloning into: $BoptestDir"
    git clone https://github.com/ibpsa/project1-boptest.git $BoptestDir
}
Set-Location $BoptestDir

Write-Step "Mapping BOPTEST REST API to host port $HostPort"
$composePath = Join-Path $BoptestDir "docker-compose.yml"
$compose = Get-Content $composePath -Raw
$desiredMapping = ('"{0}:8000"' -f $HostPort)
$updated = $compose -replace '"8000:8000"', $desiredMapping
if ($updated -ne $compose) {
    Set-Content -Path $composePath -Value $updated -NoNewline
}

Write-Step "Starting BOPTEST web, worker, and provision containers"
docker compose up -d web worker provision

Write-Step "Waiting for bestest_hydronic_heat_pump to become available"
$ready = $false
for ($i = 0; $i -lt 90; $i++) {
    try {
        $cases = Invoke-RestMethod -Uri "http://127.0.0.1:$HostPort/testcases" -TimeoutSec 5
        if ($cases | Where-Object { $_.testcaseid -eq "bestest_hydronic_heat_pump" }) {
            $ready = $true
            break
        }
    } catch {
        # Service is still starting.
    }
    Start-Sleep -Seconds 10
}
if (-not $ready) {
    throw "BOPTEST did not expose bestest_hydronic_heat_pump. Check: docker compose logs -f provision"
}

Write-Step "Updating backend/.env"
$envLines = Get-Content $EnvPath
$hasUrl = $false
$hasTestcase = $false
for ($i = 0; $i -lt $envLines.Count; $i++) {
    if ($envLines[$i] -match '^BOPTEST_URL=') {
        $envLines[$i] = "BOPTEST_URL=http://127.0.0.1:$HostPort"
        $hasUrl = $true
    } elseif ($envLines[$i] -match '^BOPTEST_TESTCASE=') {
        $envLines[$i] = "BOPTEST_TESTCASE=bestest_hydronic_heat_pump"
        $hasTestcase = $true
    }
}
if (-not $hasUrl) {
    $envLines += "BOPTEST_URL=http://127.0.0.1:$HostPort"
}
if (-not $hasTestcase) {
    $envLines += "BOPTEST_TESTCASE=bestest_hydronic_heat_pump"
}
Set-Content -Path $EnvPath -Value $envLines

if (-not $SkipExperiment) {
    Write-Step "Running EXP-16 against BOPTEST"
    $pythonExe = Join-Path $BackendDir ".venv\Scripts\python.exe"
    if (-not (Test-Path $pythonExe)) {
        throw "Backend virtual environment not found: $pythonExe"
    }
    Set-Location $BackendDir
    & $pythonExe -c "from fastapi.testclient import TestClient; from app.main import app; r=TestClient(app).post('/api/v1/experiments/run',json={'experiment_code':'EXP-16','steps':48,'seed':42}).json(); print(r.get('status')); print(r.get('summary',''))"
}

Write-Host "`nBOPTEST is ready at http://127.0.0.1:$HostPort" -ForegroundColor Green
Write-Host "Stop it later with: cd $BoptestDir; docker compose down" -ForegroundColor Green

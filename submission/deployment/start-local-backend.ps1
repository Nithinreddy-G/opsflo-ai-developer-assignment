$ErrorActionPreference = "Stop"

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$environmentFile = Join-Path $repositoryRoot ".env"
$pidFile = Join-Path $PSScriptRoot "local-backend-pids.json"
$logDirectory = Join-Path $PSScriptRoot "logs"

if (-not (Test-Path -LiteralPath $environmentFile)) {
    throw "Missing .env. Copy .env.example to .env and set OPSFLO_API_TOKEN first."
}

if (Test-Path -LiteralPath $pidFile) {
    throw "Backend PID file already exists. Run stop-local-backend.ps1 or inspect the running services first."
}

$apiToken = $null
foreach ($line in [System.IO.File]::ReadAllLines($environmentFile)) {
    if ($line -match '^OPSFLO_API_TOKEN=(.+)$') {
        $apiToken = $Matches[1].Trim()
        break
    }
}
if ([string]::IsNullOrWhiteSpace($apiToken)) {
    throw "OPSFLO_API_TOKEN is empty in .env."
}

$pythonCommand = Get-Command python -ErrorAction Stop
New-Item -ItemType Directory -Force -Path $logDirectory | Out-Null
$services = @(
    @{
        Name = "Task1"
        Directory = Join-Path $repositoryRoot "task-1-maintenance-agent"
        Port = 8111
        StdoutLog = Join-Path $logDirectory "task1-api.out.log"
        StderrLog = Join-Path $logDirectory "task1-api.err.log"
    },
    @{
        Name = "Task4"
        Directory = Join-Path $repositoryRoot "task-4-rag-assistant"
        Port = 8112
        StdoutLog = Join-Path $logDirectory "task4-api.out.log"
        StderrLog = Join-Path $logDirectory "task4-api.err.log"
    },
    @{
        Name = "Gateway"
        Directory = Join-Path $repositoryRoot "local_backend"
        Port = 8110
        StdoutLog = Join-Path $logDirectory "gateway.out.log"
        StderrLog = Join-Path $logDirectory "gateway.err.log"
    }
)

$processIds = @()
try {
    foreach ($service in $services) {
        $entryPoint = if ($service.Name -eq "Gateway") { "gateway:app" } else { "web_api:app" }
        $arguments = "-m uvicorn $entryPoint --host 127.0.0.1 --port $($service.Port)"
        $process = Start-Process `
            -FilePath $pythonCommand.Source `
            -ArgumentList $arguments `
            -WorkingDirectory $service.Directory `
            -RedirectStandardOutput $service.StdoutLog `
            -RedirectStandardError $service.StderrLog `
            -PassThru
        $processIds += [PSCustomObject]@{
            Id = $process.Id
            Port = $service.Port
        }
    }

    $deadline = (Get-Date).AddMinutes(5)
    $ready = $false
    $headers = @{ Authorization = "Bearer $apiToken" }
    while ((Get-Date) -lt $deadline) {
        try {
            $health = Invoke-RestMethod `
                -Uri "http://127.0.0.1:8110/health" `
                -Headers $headers `
                -TimeoutSec 5
            if ($health.status -eq "ok") {
                $ready = $true
                break
            }
        }
        catch {
            Start-Sleep -Seconds 3
        }
    }

    if (-not $ready) {
        throw "Local services did not become ready within five minutes. Inspect logs in deployment\logs."
    }

    $processIds | ConvertTo-Json | Set-Content -LiteralPath $pidFile -Encoding UTF8
    Write-Host "Task 1, Task 4, and the authenticated gateway are ready."
    Write-Host "In another terminal, run: cloudflared tunnel --url http://127.0.0.1:8110"
}
catch {
    foreach ($process in $processIds) {
        if (Get-Process -Id $process.Id -ErrorAction SilentlyContinue) {
            Stop-Process -Id $process.Id
        }
    }
    throw
}

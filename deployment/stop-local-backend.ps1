$ErrorActionPreference = "Stop"

$pidFile = Join-Path $PSScriptRoot "local-backend-pids.json"
if (-not (Test-Path -LiteralPath $pidFile)) {
    Write-Host "No local backend PID file found."
    exit 0
}

$processIds = @(Get-Content -LiteralPath $pidFile -Raw | ConvertFrom-Json)
foreach ($process in $processIds) {
    $runningProcess = Get-CimInstance Win32_Process `
        -Filter "ProcessId = $($process.Id)" `
        -ErrorAction SilentlyContinue
    if ($runningProcess -and $runningProcess.CommandLine -match "uvicorn.*--port $($process.Port)( |$)") {
        Stop-Process -Id $process.Id
    }
}
Remove-Item -LiteralPath $pidFile
Write-Host "Local OpsFlo backend processes stopped."

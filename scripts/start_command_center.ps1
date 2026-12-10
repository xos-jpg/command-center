param(
    [switch]$Browser,
    [switch]$SkipAutoSync
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Pythonw = Join-Path $ProjectRoot ".venv\Scripts\pythonw.exe"
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$HealthUrl = "http://127.0.0.1:8787/api/health"
$AppUrl = "http://127.0.0.1:8787"

function Test-ServerReady {
    try {
        $resp = Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 2 -ErrorAction Stop
        return ($resp.status -eq "ok")
    } catch {
        return $false
    }
}

$Exe = if (Test-Path $Pythonw) { $Pythonw } else { $Python }
$OutLog = Join-Path $ProjectRoot "data\server.out.log"
$ErrLog = Join-Path $ProjectRoot "data\server.err.log"
$AutoSyncLog = Join-Path $ProjectRoot "data\autosync.log"

if (-not (Test-ServerReady)) {
    if (-not $SkipAutoSync) {
        $SyncScript = Join-Path $PSScriptRoot "sync_pc.ps1"
        if (Test-Path $SyncScript) {
            try {
                & $SyncScript -Mode Pull -NoStopServer -SkipProfile *>> $AutoSyncLog
            } catch {
                "[$(Get-Date -Format o)] Auto-pull skipped/failed: $_" | Add-Content -Encoding UTF8 $AutoSyncLog
            }
        }
    }
    Start-Process -FilePath $Python `
        -ArgumentList "-m uvicorn server.app:app --host 127.0.0.1 --port 8787 --no-use-colors" `
        -WorkingDirectory $ProjectRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $OutLog `
        -RedirectStandardError $ErrLog

    for ($i = 0; $i -lt 25; $i++) {
        Start-Sleep -Milliseconds 400
        if (Test-ServerReady) { break }
    }
}

$UseDesktopShell = $false
if (-not $Browser) {
    try {
        & $Python -c "import webview" 2>$null
        if ($LASTEXITCODE -eq 0) { $UseDesktopShell = $true }
    } catch {
        $UseDesktopShell = $false
    }
}

if ($UseDesktopShell) {
    Start-Process -FilePath $Exe `
        -ArgumentList "-m server.desktop_shell" `
        -WorkingDirectory $ProjectRoot `
        -WindowStyle Hidden
    exit 0
}

$BrowserCandidates = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Microsoft\Edge\Application\msedge.exe"
)

$BrowserExe = $BrowserCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($BrowserExe) {
    Start-Process -FilePath $BrowserExe -ArgumentList "--app=$AppUrl"
} else {
    Start-Process $AppUrl
}

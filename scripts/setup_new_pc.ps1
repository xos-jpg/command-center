<#
.SYNOPSIS
    One-step bootstrap script to install Personal Command Center + Antigravity profile on PC #2.

.DESCRIPTION
    Clone `command-center` (and `lcup-med-studio`) to `%USERPROFILE%\.gemini\antigravity\scratch\`,
    then run:
        powershell -ExecutionPolicy Bypass -File .\scripts\setup_new_pc.ps1 -PullState
#>
param(
    [switch]$SkipVenv,
    [switch]$SkipProfile,
    [switch]$PullState,
    [switch]$SkipTests,
    [switch]$SkipShortcut
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$VenvDir = Join-Path $ProjectRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$ProfileDir = Join-Path $ProjectRoot "antigravity_profile"

Write-Host "`n=== Personal Command Center — New PC Setup ===" -ForegroundColor Cyan
Write-Host "Install directory : $ProjectRoot`n"

if (-not $SkipVenv) {
    $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCmd) {
        Write-Host "Creating Python .venv with uv..." -ForegroundColor Cyan
        & uv venv $VenvDir
        if ($LASTEXITCODE -ne 0) { throw "uv venv failed." }
        & uv pip install --python $VenvPython -r (Join-Path $ProjectRoot "pyproject.toml") --extra dev
        if ($LASTEXITCODE -ne 0) { throw "uv pip install failed." }
    } else {
        Write-Host "uv not found; falling back to python -m venv..." -ForegroundColor Yellow
        & python -m venv $VenvDir
        if ($LASTEXITCODE -ne 0) { throw "python -m venv failed." }
        & $VenvPython -m pip install -e "$ProjectRoot[dev]"
        if ($LASTEXITCODE -ne 0) { throw "pip install failed." }
    }
}

New-Item -ItemType Directory -Force -Path (Join-Path $ProjectRoot "data") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $ProjectRoot "exports") | Out-Null

if (-not $SkipProfile) {
    & (Join-Path $PSScriptRoot "sync_pc.ps1") -Mode Pull -SkipGit -SkipDb -NoStopServer -ErrorAction Stop | Out-Null
}

$ManifestPath = Join-Path $ProfileDir "plugins_manifest.json"
if (Test-Path $ManifestPath) {
    Write-Host "`n=== Antigravity Plugins Checklist ===" -ForegroundColor Cyan
    $manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json
    $manifest.PSObject.Properties | ForEach-Object {
        $id = if ($_.Value.id) { $_.Value.id } else { $_.Name }
        Write-Host "  - $($_.Name) ($id)"
    }
}

Write-Host "`n=== Google Account Sign-In Checklist ===" -ForegroundColor Cyan
Write-Host "  - gmail     -> vincentchristian.tan@email.lcup.edu.ph (LCUP default)"
Write-Host "  - gdrive    -> tan.vincentchristian@gmail.com (Personal default) + LCUP"
Write-Host "  - gcalendar -> tan.vincentchristian@gmail.com (Personal default)"
Write-Host "`n[NOTE] Keep scheduled sidecar automations enabled on ONE primary PC only." -ForegroundColor Yellow

if ($PullState) {
    Write-Host "`nPulling latest Command Center DB state from Google Drive..." -ForegroundColor Cyan
    & $VenvPython (Join-Path $ProjectRoot "collector\sync.py") --pull-state
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if (-not $SkipShortcut) {
    try {
        $DesktopDir = [Environment]::GetFolderPath("Desktop")
        $ShortcutPath = Join-Path $DesktopDir "Command Center.lnk"
        $VenvPythonw = Join-Path $VenvDir "Scripts\pythonw.exe"
        $ShortcutTarget = if (Test-Path $VenvPythonw) { $VenvPythonw } else { $VenvPython }
        $WshShell = New-Object -ComObject WScript.Shell
        $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
        $existingIcon = $Shortcut.IconLocation
        $Shortcut.TargetPath = $ShortcutTarget
        $Shortcut.Arguments = "-m server.launcher"
        $Shortcut.WorkingDirectory = $ProjectRoot
        $Shortcut.Description = "Personal Command Center (silent launcher; auto-syncs on open & close)"
        if ([string]::IsNullOrWhiteSpace($existingIcon) -or $existingIcon -eq ",0") {
            $Shortcut.IconLocation = "%SystemRoot%\System32\SHELL32.dll,17"
        }
        $Shortcut.Save()
        Write-Host "[OK] Created Desktop shortcut: $ShortcutPath" -ForegroundColor Green

        $StartupShortcutPath = Join-Path ([Environment]::GetFolderPath("Startup")) "Command Center.lnk"
        if (Test-Path $StartupShortcutPath) {
            $StartupShortcut = $WshShell.CreateShortcut($StartupShortcutPath)
            if ($StartupShortcut.TargetPath -match "powershell\.exe$") {
                $startupIcon = $StartupShortcut.IconLocation
                $StartupShortcut.TargetPath = $ShortcutTarget
                $StartupShortcut.Arguments = "-m server.launcher"
                $StartupShortcut.WorkingDirectory = $ProjectRoot
                $StartupShortcut.Description = "Personal Command Center (silent launcher; auto-syncs on open & close)"
                if ([string]::IsNullOrWhiteSpace($startupIcon) -or $startupIcon -eq ",0") {
                    $StartupShortcut.IconLocation = "%SystemRoot%\System32\SHELL32.dll,17"
                }
                $StartupShortcut.Save()
                Write-Host "[OK] Upgraded Startup shortcut: $StartupShortcutPath" -ForegroundColor Green
            }
        }
    } catch {
        Write-Host "[!] Could not create Desktop shortcut: $_" -ForegroundColor Yellow
    }
}

if (-not $SkipTests) {
    Write-Host "`nRunning pytest..." -ForegroundColor Cyan
    & $VenvPython -m pytest (Join-Path $ProjectRoot "tests") -q
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "`n[OK] Personal Command Center ready at $ProjectRoot" -ForegroundColor Green

<#
.SYNOPSIS
    Daily two-PC sync helper for Personal Command Center + Antigravity profile.

.DESCRIPTION
    -Mode Pull : Stop local Command Center server if running, pull Git repos (when remotes exist),
                 apply antigravity_profile/ to ~/.gemini/config/, pull SQLite state from Drive,
                 and optionally relaunch Command Center (-Launch).
    -Mode Push : Export ~/.gemini/config/ customizations to antigravity_profile/, push SQLite state
                 to Drive, and show Git status (or commit+push with -GitPush).
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("Pull", "Push")]
    [string]$Mode,
    [switch]$Force,
    [switch]$SkipGit,
    [switch]$SkipProfile,
    [switch]$GitPush,
    [switch]$Launch,
    [switch]$NoStopServer,
    [switch]$SkipDb
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$ProfileDir = Join-Path $ProjectRoot "antigravity_profile"
$GeminiConfigDir = Join-Path $env:USERPROFILE ".gemini\config"
$StudioRoot = if ($env:LCUP_STUDIO_ROOT) { $env:LCUP_STUDIO_ROOT } else { Join-Path $env:USERPROFILE ".gemini\antigravity\scratch\lcup-med-studio" }

function Copy-FileIfChanged {
    param([string]$Src, [string]$Dst, [switch]$BackupExisting, [switch]$SkipIfDstNewer)
    if (-not (Test-Path $Src)) { return }
    $DstDir = Split-Path -Parent $Dst
    New-Item -ItemType Directory -Force -Path $DstDir | Out-Null
    if (Test-Path $Dst) {
        $srcHash = (Get-FileHash -Path $Src -Algorithm SHA256).Hash
        $dstHash = (Get-FileHash -Path $Dst -Algorithm SHA256).Hash
        if ($srcHash -eq $dstHash) { return }
        if ($SkipIfDstNewer) {
            $srcTime = (Get-Item $Src).LastWriteTimeUtc
            $dstTime = (Get-Item $Dst).LastWriteTimeUtc
            if ($dstTime -gt $srcTime) {
                Write-Host "[SKIP newer local] $Dst" -ForegroundColor Yellow
                return
            }
        }
        if ($BackupExisting) {
            Copy-Item -Path $Dst -Destination "$Dst.bak" -Force
        }
    }
    Copy-Item -Path $Src -Destination $Dst -Force
}

function Export-AntigravityProfile {
    if (-not (Test-Path $GeminiConfigDir)) {
        Write-Host "[!] $GeminiConfigDir not found; skipping profile export." -ForegroundColor Yellow
        return
    }
    New-Item -ItemType Directory -Force -Path $ProfileDir | Out-Null
    Copy-FileIfChanged -Src (Join-Path $GeminiConfigDir "AGENTS.md") -Dst (Join-Path $ProfileDir "AGENTS.md")

    $RulesSrc = Join-Path $GeminiConfigDir "rules"
    $RulesDst = Join-Path $ProfileDir "rules"
    if (Test-Path $RulesSrc) {
        Get-ChildItem $RulesSrc -Filter "*.md" -File | ForEach-Object {
            Copy-FileIfChanged -Src $_.FullName -Dst (Join-Path $RulesDst $_.Name)
        }
    }

    $SkillsRoot = Join-Path $GeminiConfigDir "skills"
    if (Test-Path $SkillsRoot) {
        Get-ChildItem $SkillsRoot -Directory | Where-Object { $_.Name -notmatch '^[._]' } | ForEach-Object {
            $sSrc = $_.FullName
            $sDst = Join-Path $ProfileDir "skills\$($_.Name)"
            Get-ChildItem $sSrc -Recurse -File | ForEach-Object {
                $rel = $_.FullName.Substring($sSrc.Length).TrimStart("\")
                Copy-FileIfChanged -Src $_.FullName -Dst (Join-Path $sDst $rel)
            }
        }
    }

    $SidecarsRoot = Join-Path $GeminiConfigDir "sidecars"
    if (Test-Path $SidecarsRoot) {
        Get-ChildItem $SidecarsRoot -Directory | Where-Object { $_.Name -notmatch '^[._]' } | ForEach-Object {
            $scJson = Join-Path $_.FullName "sidecar.json"
            if (Test-Path $scJson) {
                Copy-FileIfChanged -Src $scJson -Dst (Join-Path $ProfileDir "sidecars\$($_.Name)\sidecar.json")
            }
        }
    }

    [ordered]@{
        exported_at = (Get-Date).ToString("o")
        hostname    = $env:COMPUTERNAME
    } | ConvertTo-Json -Depth 2 | Set-Content -Encoding UTF8 (Join-Path $ProfileDir "profile_meta.json")

    $CfgPath = Join-Path $GeminiConfigDir "config.json"
    if (Test-Path $CfgPath) {
        $cfg = Get-Content $CfgPath -Raw | ConvertFrom-Json
        $manifest = [ordered]@{}
        if ($cfg.plugins) {
            $cfg.plugins.PSObject.Properties | Sort-Object Name | ForEach-Object {
                $p = $_.Value
                $entry = [ordered]@{}
                if ($p.installedFrom) {
                    $entry["id"] = $p.installedFrom.id
                    $entry["marketplace"] = $p.installedFrom.marketplace
                    $entry["version"] = $p.installedFrom.version
                } elseif ($null -ne $p.enabled) {
                    $entry["enabled"] = $p.enabled
                }
                $manifest[$_.Name] = $entry
            }
        }
        $manifest | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $ProfileDir "plugins_manifest.json")
    }
    Write-Host "[OK] Exported Antigravity profile -> $ProfileDir" -ForegroundColor Green
}

function Import-AntigravityProfile {
    if (-not (Test-Path $ProfileDir)) {
        Write-Host "[!] $ProfileDir not found; skipping profile import." -ForegroundColor Yellow
        return
    }
    New-Item -ItemType Directory -Force -Path $GeminiConfigDir | Out-Null
    $skipNewer = -not $Force
    Copy-FileIfChanged -Src (Join-Path $ProfileDir "AGENTS.md") -Dst (Join-Path $GeminiConfigDir "AGENTS.md") -BackupExisting -SkipIfDstNewer:$skipNewer

    $RulesSrc = Join-Path $ProfileDir "rules"
    $RulesDst = Join-Path $GeminiConfigDir "rules"
    if (Test-Path $RulesSrc) {
        Get-ChildItem $RulesSrc -Filter "*.md" -File | ForEach-Object {
            Copy-FileIfChanged -Src $_.FullName -Dst (Join-Path $RulesDst $_.Name) -BackupExisting -SkipIfDstNewer:$skipNewer
        }
    }

    $SkillsSrc = Join-Path $ProfileDir "skills"
    $SkillsDst = Join-Path $GeminiConfigDir "skills"
    if (Test-Path $SkillsSrc) {
        Get-ChildItem $SkillsSrc -Recurse -File | ForEach-Object {
            $rel = $_.FullName.Substring($SkillsSrc.Length).TrimStart("\")
            Copy-FileIfChanged -Src $_.FullName -Dst (Join-Path $SkillsDst $rel) -BackupExisting -SkipIfDstNewer:$skipNewer
        }
    }

    $SidecarsSrc = Join-Path $ProfileDir "sidecars"
    $SidecarsDst = Join-Path $GeminiConfigDir "sidecars"
    if (Test-Path $SidecarsSrc) {
        Get-ChildItem $SidecarsSrc -Recurse -File | ForEach-Object {
            $rel = $_.FullName.Substring($SidecarsSrc.Length).TrimStart("\")
            Copy-FileIfChanged -Src $_.FullName -Dst (Join-Path $SidecarsDst $rel) -BackupExisting -SkipIfDstNewer:$skipNewer
        }
    }
    Write-Host "[OK] Applied Antigravity profile -> $GeminiConfigDir" -ForegroundColor Green
}

function Stop-CommandCenterServer {
    $procs = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match "uvicorn\s+server\.app:app|server\.desktop_shell" }
    if ($procs) {
        foreach ($p in $procs) {
            Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        }
        for ($i = 0; $i -lt 15; $i++) {
            Start-Sleep -Milliseconds 200
            try {
                $null = Invoke-RestMethod -Uri "http://127.0.0.1:8787/api/health" -TimeoutSec 1 -ErrorAction Stop
            } catch {
                break
            }
        }
        Write-Host "[OK] Stopped running Command Center server" -ForegroundColor Green
    }
}

function Sync-GitRepo {
    param([string]$RepoPath, [string]$Label, [string]$Action)
    if (-not (Test-Path (Join-Path $RepoPath ".git"))) {
        Write-Host "[i] $Label has no .git repo yet; skipping." -ForegroundColor DarkGray
        return
    }
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $upstream = & git -C $RepoPath rev-parse --abbrev-ref --symbolic-full-name "@{u}" 2>$null
    $upstreamExit = $LASTEXITCODE
    $ErrorActionPreference = $prevEap
    if ($upstreamExit -ne 0) { $upstream = $null }
    if ($Action -eq "Pull") {
        if (-not $upstream) {
            Write-Host "[i] $Label has no Git remote/upstream configured yet; skipping git pull." -ForegroundColor Yellow
            return
        }
        $dirty = & git -C $RepoPath status --porcelain
        if ($dirty) {
            Write-Host "[!] $Label has uncommitted local changes; skipping git pull." -ForegroundColor Yellow
            return
        }
        & git -C $RepoPath pull --ff-only
    } else {
        Write-Host "=== Git status: $Label ===" -ForegroundColor Cyan
        & git -C $RepoPath status -sb
        if ($GitPush -and $upstream) {
            & git -C $RepoPath add -A
            $staged = & git -C $RepoPath diff --cached --name-only
            if ($staged) {
                & git -C $RepoPath commit -m "sync: update $Label"
            }
            & git -C $RepoPath push
        }
    }
}

if (-not (Test-Path $VenvPython)) {
    throw "Virtual environment not found at $VenvPython. Run scripts\setup_new_pc.ps1 first."
}

$syncArgs = @((Join-Path $ProjectRoot "collector\sync.py"))
if ($Mode -eq "Pull") {
    if (-not $NoStopServer) { Stop-CommandCenterServer }
    if (-not $SkipGit) {
        Sync-GitRepo -RepoPath $ProjectRoot -Label "command-center" -Action "Pull"
        Sync-GitRepo -RepoPath $StudioRoot -Label "lcup-med-studio" -Action "Pull"
    }
    if (-not $SkipProfile) { Import-AntigravityProfile }
    if (-not $SkipDb) {
        $syncArgs += "--pull-state"
        if ($Force) { $syncArgs += "--force" }
        & $VenvPython @syncArgs
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    if ($Launch) {
        & (Join-Path $PSScriptRoot "start_command_center.ps1") -SkipAutoSync
    }
} else {
    if (-not $SkipProfile) { Export-AntigravityProfile }
    if (-not $SkipDb) {
        $syncArgs += "--push-state"
        if ($Force) { $syncArgs += "--force" }
        & $VenvPython @syncArgs
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    if (-not $SkipGit) {
        Sync-GitRepo -RepoPath $ProjectRoot -Label "command-center" -Action "Push"
        Sync-GitRepo -RepoPath $StudioRoot -Label "lcup-med-studio" -Action "Push"
    }
}

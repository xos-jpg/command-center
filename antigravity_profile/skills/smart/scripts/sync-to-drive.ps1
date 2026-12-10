<#
.SYNOPSIS
    One-way lean mirror from local Antigravity scratch repos into Google Drive (AGY-Bridge/mirrors).
.DESCRIPTION
    Mirrors source, docs, configs, and tests into G:\My Drive\AGY-Bridge\mirrors\<repo>
    while strictly excluding virtualenvs, .git, dist/build outputs, SQLite DBs, PDFs,
    binaries, secrets (.env), files >10 MB, and NEVER deleting or modifying _from_gemini.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File sync-to-drive.ps1
    powershell -ExecutionPolicy Bypass -File sync-to-drive.ps1 -Repos selfhost-cost,voice-calc -WhatIf
#>
[CmdletBinding()]
param(
    [string[]]$Repos = @('selfhost-cost', 'creator-stack-cost', 'voice-calc', 'command-center', 'lcup-med-studio'),
    [string]$ScratchRoot = 'C:\Users\vince\.gemini\antigravity\scratch',
    [string]$MirrorRoot = 'G:\My Drive\AGY-Bridge\mirrors',
    [switch]$WhatIf
)

$ErrorActionPreference = 'Stop'

$BridgeParent = Split-Path -Parent $MirrorRoot
if (-not (Test-Path -LiteralPath $BridgeParent)) {
    throw "Google Drive bridge folder not found at '$BridgeParent'. Verify Google Drive for Desktop is running and mounted on G:\."
}

if (-not $WhatIf -and -not (Test-Path -LiteralPath $MirrorRoot)) {
    New-Item -ItemType Directory -Path $MirrorRoot -Force | Out-Null
}

# Global directory exclusions (never mirrored; _from_gemini is never purged)
$GlobalExcludeDirs = @(
    '.git',
    '.venv',
    'venv',
    'env',
    'node_modules',
    '__pycache__',
    '.pytest_cache',
    '.mypy_cache',
    '.ruff_cache',
    'dist',
    'build',
    '.next',
    'coverage',
    '*.egg-info',
    'work',
    'crops',
    'fonts',
    'exports',
    'antigravity_profile',
    '_from_gemini'
)

# Per-repo extra directory exclusions (keeps microsite public data/ JSONs while excluding command-center private DBs)
$RepoExcludeDirs = @{
    'command-center'  = @('data')
    'lcup-med-studio' = @('work', 'crops', 'fonts')
}

# Global file exclusions (secrets, databases, PDFs, compiled/media binaries)
$GlobalExcludeFiles = @(
    '.env',
    '.env.*',
    '*.pem',
    '*.key',
    '*credentials*',
    '*secret*',
    '*token*.json',
    '*.db',
    '*.db-wal',
    '*.db-shm',
    '*.sqlite',
    '*.sqlite3',
    '*.pdf',
    '*.exe',
    '*.dll',
    '*.pyd',
    '*.so',
    '*.zip',
    '*.tar',
    '*.gz',
    '*.7z',
    '*.pyc',
    '*.pyo',
    '*.ttf',
    '*.otf',
    '*.woff',
    '*.woff2',
    '*.mp4',
    '*.mp3',
    '*.wav',
    '*.png',
    '*.jpg',
    '*.jpeg',
    '*.webp',
    '*.ico',
    '*.bin'
)

$MaxBytes = 10485760 # 10 MB
$Summary = @()

foreach ($Repo in $Repos) {
    $SourceDir = Join-Path $ScratchRoot $Repo
    $DestDir = Join-Path $MirrorRoot $Repo
    $InboxDir = Join-Path $DestDir '_from_gemini'

    if (-not (Test-Path -LiteralPath $SourceDir)) {
        Write-Warning "Skipping '$Repo': source directory not found ($SourceDir)."
        continue
    }

    $ExcludeDirs = @() + $GlobalExcludeDirs + @($InboxDir)
    if ($RepoExcludeDirs.ContainsKey($Repo)) {
        foreach ($Extra in $RepoExcludeDirs[$Repo]) {
            $ExcludeDirs += $Extra
            $ExcludeDirs += (Join-Path $SourceDir $Extra)
        }
    }

    $RoboArgs = @(
        $SourceDir,
        $DestDir,
        '/MIR',
        '/FFT',
        '/R:2',
        '/W:1',
        "/MAX:$MaxBytes",
        '/NP',
        '/NDL',
        '/NJH',
        '/NJS'
    )
    if ($WhatIf) {
        $RoboArgs += '/L'
    }
    $RoboArgs += '/XD'
    $RoboArgs += $ExcludeDirs
    $RoboArgs += '/XF'
    $RoboArgs += $GlobalExcludeFiles

    $null = & robocopy @RoboArgs
    $ExitCode = $LASTEXITCODE
    if ($ExitCode -ge 8) {
        throw "robocopy failed for '$Repo' with exit code $ExitCode."
    }

    if (-not $WhatIf) {
        if (-not (Test-Path -LiteralPath $InboxDir)) {
            New-Item -ItemType Directory -Path $InboxDir -Force | Out-Null
        }
        $KeepFile = Join-Path $InboxDir '.keep'
        if (-not (Test-Path -LiteralPath $KeepFile)) {
            Set-Content -LiteralPath $KeepFile -Value "Gemini app Tasks write review reports and proposed file patches here. Never overwrite mirror originals." -Encoding UTF8
        }
    }

    $MirroredCount = 0
    $MirroredKB = 0
    $InboxPending = 0
    if (Test-Path -LiteralPath $DestDir) {
        $AllFiles = Get-ChildItem -LiteralPath $DestDir -File -Recurse -ErrorAction SilentlyContinue
        foreach ($F in $AllFiles) {
            if ($F.FullName.StartsWith($InboxDir, [System.StringComparison]::OrdinalIgnoreCase)) {
                if ($F.Name -notin @('.keep', 'desktop.ini', '.DS_Store')) {
                    $InboxPending++
                }
            } else {
                $MirroredCount++
                $MirroredKB += [math]::Round($F.Length / 1KB, 1)
            }
        }
    }

    $Summary += [PSCustomObject]@{
        Repo          = $Repo
        Mode          = $(if ($WhatIf) { 'WhatIf' } else { 'Synced' })
        Files         = $MirroredCount
        SizeKB        = [math]::Round($MirroredKB, 1)
        InboxPending  = $InboxPending
        RoboExitCode  = $ExitCode
    }
}

$Summary | Format-Table -AutoSize
Write-Output "Drive mirror root (already synced via Drive for Desktop): $MirrorRoot"
Write-Output "In Gemini app -> Add from Drive -> My Drive > AGY-Bridge > mirrors > <repo>"

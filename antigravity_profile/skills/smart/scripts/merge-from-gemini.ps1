<#
.SYNOPSIS
    Diff, selectively apply, and optionally clear staged Gemini app Task outputs from _from_gemini.
.DESCRIPTION
    Reads G:\My Drive\AGY-Bridge\mirrors\<repo>\_from_gemini, separates review reports (review*.md / audit*.md)
    from proposed repo file patches, shows git unified diffs against the local repo, and only applies
    approved patches when -Apply or -Interactive is specified.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File merge-from-gemini.ps1 -Repo selfhost-cost
    powershell -ExecutionPolicy Bypass -File merge-from-gemini.ps1 -Repo selfhost-cost -Interactive -ClearAfterApply
    powershell -ExecutionPolicy Bypass -File merge-from-gemini.ps1 -Repo selfhost-cost -Apply -ClearAfterApply
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Repo,
    [string]$ScratchRoot = 'C:\Users\vince\.gemini\antigravity\scratch',
    [string]$MirrorRoot = 'G:\My Drive\AGY-Bridge\mirrors',
    [switch]$Apply,
    [switch]$Interactive,
    [switch]$ClearAfterApply,
    [switch]$ClearReports
)

$ErrorActionPreference = 'Stop'

$RepoDir = Join-Path $ScratchRoot $Repo
$InboxDir = Join-Path (Join-Path $MirrorRoot $Repo) '_from_gemini'

if (-not (Test-Path -LiteralPath $RepoDir)) {
    throw "Local repo not found: $RepoDir"
}
if (-not (Test-Path -LiteralPath $InboxDir)) {
    Write-Output "No _from_gemini folder found for '$Repo' at $InboxDir."
    exit 0
}

$IgnoredNames = @('.keep', 'desktop.ini', '.DS_Store')
$BlockedRelPrefixes = @('.git\', '.venv\', 'venv\')
$BlockedFilePatterns = @('.env', '.env.*', '*.key', '*.pem', '*.db', '*.sqlite', '*.sqlite3')

$StagedFiles = Get-ChildItem -LiteralPath $InboxDir -File -Recurse -ErrorAction SilentlyContinue |
    Where-Object { $IgnoredNames -notcontains $_.Name }

if (-not $StagedFiles -or $StagedFiles.Count -eq 0) {
    Write-Output "Inbox clean: no pending files in $InboxDir"
    exit 0
}

$Reports = @()
$Patches = @()

foreach ($File in $StagedFiles) {
    $RelPath = $File.FullName.Substring($InboxDir.Length).TrimStart('\', '/')
    if ($RelPath -match '^(review|audit|report).*\.md$' -and ($RelPath -notmatch '[\\/]')) {
        $Reports += [PSCustomObject]@{ File = $File; RelPath = $RelPath }
    } else {
        $Patches += [PSCustomObject]@{ File = $File; RelPath = $RelPath }
    }
}

if ($Reports.Count -gt 0) {
    Write-Output "=== Review Reports ($($Reports.Count)) ==="
    foreach ($R in $Reports) {
        Write-Output "--- $($R.RelPath) ---"
        Get-Content -LiteralPath $R.File.FullName -TotalCount 60 | Write-Output
        if ($ClearReports -and ($Apply -or $Interactive)) {
            Remove-Item -LiteralPath $R.File.FullName -Force
            Write-Output "[CLEARED REPORT] $($R.RelPath)"
        }
    }
}

if ($Patches.Count -eq 0) {
    Write-Output "No proposed code/data patches staged in _from_gemini."
    exit 0
}

$GitExe = Get-Command git -ErrorAction SilentlyContinue
$AppliedCount = 0
$SkippedCount = 0

Write-Output "=== Proposed Patches ($($Patches.Count)) ==="
foreach ($P in $Patches) {
    $RelPath = $P.RelPath
    if ($RelPath -match '(^|[\\/])\.\.([\\/]|$)') {
        Write-Warning "BLOCKED unsafe path traversal: $RelPath"
        $SkippedCount++
        continue
    }

    $IsBlocked = $false
    foreach ($Prefix in $BlockedRelPrefixes) {
        if ($RelPath.StartsWith($Prefix, [System.StringComparison]::OrdinalIgnoreCase)) {
            $IsBlocked = $true
        }
    }
    foreach ($Pat in $BlockedFilePatterns) {
        if ($P.File.Name -like $Pat) {
            $IsBlocked = $true
        }
    }
    if ($IsBlocked) {
        Write-Warning "BLOCKED protected target path: $RelPath"
        $SkippedCount++
        continue
    }

    $TargetPath = Join-Path $RepoDir $RelPath
    $TargetExists = Test-Path -LiteralPath $TargetPath

    Write-Output ""
    Write-Output "--- Patch: $RelPath ($(if ($TargetExists) { 'MODIFIED' } else { 'NEW FILE' })) ---"

    if ($TargetExists) {
        if ($GitExe) {
            $DiffOutput = & git diff --no-index --no-color -- $TargetPath $P.File.FullName 2>&1
            if ($DiffOutput) {
                $DiffOutput | Select-Object -First 120 | Write-Output
            } else {
                Write-Output "(No textual diff - files are identical)"
            }
        } else {
            Write-Output "Existing: $((Get-Item -LiteralPath $TargetPath).Length) bytes -> Staged: $($P.File.Length) bytes"
        }
    } else {
        Get-Content -LiteralPath $P.File.FullName -TotalCount 40 | Write-Output
    }

    $ShouldApply = $false
    if ($Interactive) {
        $Choice = Read-Host "Apply '$RelPath' to $Repo? [y]es / [n]o / [q]uit"
        if ($Choice -match '^q') {
            Write-Output "Aborted remaining patches."
            break
        }
        if ($Choice -match '^y') {
            $ShouldApply = $true
        }
    } elseif ($Apply) {
        $ShouldApply = $true
    }

    if ($ShouldApply) {
        $TargetParent = Split-Path -Parent $TargetPath
        if (-not (Test-Path -LiteralPath $TargetParent)) {
            New-Item -ItemType Directory -Path $TargetParent -Force | Out-Null
        }
        Copy-Item -LiteralPath $P.File.FullName -Destination $TargetPath -Force
        Write-Output "[APPLIED] $TargetPath"
        $AppliedCount++

        if ($ClearAfterApply) {
            Remove-Item -LiteralPath $P.File.FullName -Force
            Write-Output "[CLEARED] $($P.File.FullName)"
        }
    } else {
        $SkippedCount++
    }
}

# Remove empty subdirectories left inside _from_gemini after clearing
if ($ClearAfterApply -and $AppliedCount -gt 0) {
    Get-ChildItem -LiteralPath $InboxDir -Directory -Recurse |
        Sort-Object { $_.FullName.Length } -Descending |
        ForEach-Object {
            if (-not (Get-ChildItem -LiteralPath $_.FullName -Force)) {
                Remove-Item -LiteralPath $_.FullName -Force
            }
        }
}

Write-Output ""
Write-Output "Summary for '$Repo': Applied=$AppliedCount | Previewed/Skipped=$SkippedCount | Reports=$($Reports.Count)"
if (-not $Apply -and -not $Interactive) {
    Write-Output "Dry-run preview only. Re-run with -Interactive or -Apply (plus -ClearAfterApply) to merge approved files."
}

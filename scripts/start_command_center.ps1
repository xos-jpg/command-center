param(
    [switch]$Browser,
    [switch]$SkipAutoSync
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Pythonw = Join-Path $ProjectRoot ".venv\Scripts\pythonw.exe"
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Exe = if (Test-Path $Pythonw) { $Pythonw } else { $Python }

# Self-upgrade legacy powershell.exe Desktop shortcut so PC #2 stops flashing a console on next launch.
try {
    $ShortcutPath = Join-Path ([Environment]::GetFolderPath("Desktop")) "Command Center.lnk"
    if (Test-Path $ShortcutPath) {
        $WshShell = New-Object -ComObject WScript.Shell
        $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
        if ($Shortcut.TargetPath -match "powershell\.exe$") {
            $existingIcon = $Shortcut.IconLocation
            $Shortcut.TargetPath = $Exe
            $Shortcut.Arguments = "-m server.launcher"
            $Shortcut.WorkingDirectory = $ProjectRoot
            $Shortcut.Description = "Personal Command Center (silent launcher; auto-syncs on open & close)"
            if ([string]::IsNullOrWhiteSpace($existingIcon) -or $existingIcon -eq ",0") {
                $Shortcut.IconLocation = "%SystemRoot%\System32\SHELL32.dll,17"
            }
            $Shortcut.Save()
        }
    }
} catch {
    # Non-fatal if Desktop shortcut cannot be inspected or updated.
}

$LauncherArgs = @("-m", "server.launcher")
if ($Browser) { $LauncherArgs += "--browser" }
if ($SkipAutoSync) { $LauncherArgs += "--skip-auto-sync" }

Start-Process -FilePath $Exe `
    -ArgumentList $LauncherArgs `
    -WorkingDirectory $ProjectRoot `
    -WindowStyle Hidden `
    -Wait

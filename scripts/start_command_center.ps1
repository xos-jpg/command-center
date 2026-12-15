param(
    [switch]$Browser,
    [switch]$SkipAutoSync
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Pythonw = Join-Path $ProjectRoot ".venv\Scripts\pythonw.exe"
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Exe = if (Test-Path $Pythonw) { $Pythonw } else { $Python }

# Self-upgrade legacy powershell.exe Desktop & Startup shortcuts so neither PC flashes/holds a console.
try {
    $WshShell = New-Object -ComObject WScript.Shell
    $ShortcutPaths = @(
        (Join-Path ([Environment]::GetFolderPath("Desktop")) "Command Center.lnk"),
        (Join-Path ([Environment]::GetFolderPath("Startup")) "Command Center.lnk")
    )
    foreach ($ShortcutPath in $ShortcutPaths) {
        if (Test-Path $ShortcutPath) {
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
    }
} catch {
    # Non-fatal if shortcuts cannot be inspected or updated.
}

$LauncherArgs = @("-m", "server.launcher")
if ($Browser) { $LauncherArgs += "--browser" }
if ($SkipAutoSync) { $LauncherArgs += "--skip-auto-sync" }

Start-Process -FilePath $Exe `
    -ArgumentList $LauncherArgs `
    -WorkingDirectory $ProjectRoot `
    -WindowStyle Hidden

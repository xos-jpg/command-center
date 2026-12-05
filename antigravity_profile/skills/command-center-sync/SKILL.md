---
name: command-center-sync
description: Refresh Vince's Personal Command Center (Gmail, Google Calendar, Google Drive radar, and local lcup-med-studio artifacts), rebuild the portable single-file HTML snapshot, and upload it to Google Drive. Use when the user asks to refresh or update the command center.
---

# Personal Command Center Sync

Refresh live Google Workspace feeds (LCUP + Personal) and local `lcup-med-studio` artifacts into `C:\Users\vince\.gemini\antigravity\scratch\command-center\data\command_center.db`, rebuild `exports\command_center_snapshot.html`, and update the portable snapshot on Google Drive.

## Prerequisites

Make sure the `gmail`, `gcalendar`, and `gdrive` CLIs are registered on PATH if this is a fresh session:

```powershell
& "C:\Users\vince\.gemini\config\plugins\gmail\skills\gmail\scripts\gmail.cmd" --version
& "C:\Users\vince\.gemini\config\plugins\gcalendar\skills\gcalendar\scripts\gcalendar.cmd" --version
& "C:\Users\vince\.gemini\config\plugins\gdrive\skills\gdrive\scripts\gdrive.cmd" --version
```

## Full Refresh + Drive Snapshot Upload

Run the collector using the project's `.venv`:

```powershell
C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe `
  C:\Users\vince\.gemini\antigravity\scratch\command-center\collector\sync.py `
  --full --export-html --upload-drive
```

For a fast local-only refresh (re-scanning `lcup-med-studio` PDFs and daily digests without touching Google APIs):

```powershell
C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe `
  C:\Users\vince\.gemini\antigravity\scratch\command-center\collector\sync.py `
  --local-only --export-html
```

For two-PC SQLite state & Antigravity profile sync (push before switching PCs, pull on the other PC):

```powershell
powershell -ExecutionPolicy Bypass -File C:\Users\vince\.gemini\antigravity\scratch\command-center\scripts\sync_pc.ps1 -Mode Push
powershell -ExecutionPolicy Bypass -File C:\Users\vince\.gemini\antigravity\scratch\command-center\scripts\sync_pc.ps1 -Mode Pull -Launch
```

## Reporting to the User

Parse the JSON summary printed by `sync.py` and summarize:
- Sync status and counts (`emails`, `events`, `drive_files`, `drive_new`, `studio_artifacts`)
- Any errors reported in `errors`
- The `snapshot_drive_url` link (if uploaded) and the local dashboard URL (`http://127.0.0.1:8787`)

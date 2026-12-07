# Personal Command Center (`command-center`) Rules

Follow these standards whenever modifying, syncing, testing, or launching `C:\Users\vince\.gemini\antigravity\scratch\command-center`.

## 1. Architecture Map
- **`collector/`**: `sync.py` (orchestrator), `classifier.py` (subject/category/priority rules), `config_loader.py` (reads `lcup-med-studio/config.json`), `studio_scanner.py` (scans local studio artifacts), `workspace_cli.py` (Gmail/Calendar/Drive CLI wrappers + Drive upload).
- **`server/`**: `app.py` (FastAPI endpoints + static web serving), `db.py` (SQLite WAL schema + triage/task/deadline/focus persistence), `payload.py` (bootstrap JSON builder).
- **`exporter/`**: `static_export.py` (builds portable single-file `exports/command_center_snapshot.html` + `exports/snapshot_meta.json`).
- **`web/`**: `index.html`, `app.js`, `styles.css`.
- **`scripts/`**: `start_command_center.ps1` (launches hidden `uvicorn` on `127.0.0.1:8787`, polls `/api/health`, opens browser app mode).
- **`data/`**: `command_center.db` (SQLite WAL database).

## 2. Single Source of Truth
- `collector/config_loader.py` reads subjects, themes, Google accounts, Drive folder IDs, and professor allowlists **read-only** from `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\config.json`.
- **Never** hardcode duplicate subject lists, theme palettes, or Drive folder IDs inside `command-center`.

## 3. Runtime & Verification Commands
Always use the project virtual environment interpreter:
`C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe`

- **Mandatory test suite after any code edit**:
  ```powershell
  & "C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe" -m pytest "C:\Users\vince\.gemini\antigravity\scratch\command-center\tests" -q
  ```
- **Full sync + HTML export + Drive upload**:
  ```powershell
  & "C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe" "C:\Users\vince\.gemini\antigravity\scratch\command-center\collector\sync.py" --full --export-html --upload-drive
  ```
- **Local-only sync + HTML export** (re-scans `lcup-med-studio` without hitting Google APIs):
  ```powershell
  & "C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe" "C:\Users\vince\.gemini\antigravity\scratch\command-center\collector\sync.py" --local-only --export-html
  ```
- **Two-PC sync** (code + Antigravity profile + SQLite DB snapshot):
  ```powershell
  powershell -ExecutionPolicy Bypass -File "C:\Users\vince\.gemini\antigravity\scratch\command-center\scripts\sync_pc.ps1" -Mode Push -GitPush
  powershell -ExecutionPolicy Bypass -File "C:\Users\vince\.gemini\antigravity\scratch\command-center\scripts\sync_pc.ps1" -Mode Pull -Launch
  ```
- **Launch / health check**: `scripts\start_command_center.ps1` → `http://127.0.0.1:8787/api/health`.

## 4. Data & API Invariants
- Keep SQLite in WAL mode (`PRAGMA journal_mode = WAL`) with `PRAGMA foreign_keys = ON`.
- Compute and store timestamps in `Asia/Manila` (`zoneinfo.ZoneInfo("Asia/Manila")`).
- Preserve user triage state (`pinned`, `done`, `irrelevant`, `hidden`, `snoozed_until`, `note`) across sync runs — never overwrite triage flags on re-sync.
- Keep `VALID_TRIAGE_TYPES`, `VALID_BULK_TYPES`, and `VALID_BULK_ACTIONS` synchronized across `server/app.py`, `server/db.py`, and `web/app.js`.

## 5. Auto-Push Verified App & UI Changes (Two-PC Sync)
- After completing and verifying app code, UI, script, or rule edits in `command-center` (with `pytest` passing), **automatically** commit with a concise descriptive message and push to `origin/main` so Vince's other PC picks up the update on next cold launch via `start_command_center.ps1`.
- Stage only intentional tracked/project changes (never commit secrets, `.venv/`, `data/`, `exports/`, or `*.egg-info/`).
- Skip auto-push only if Vince explicitly asks to hold off, tests fail, or `git push` is rejected (e.g., remote ahead — report the error instead of force-pushing).

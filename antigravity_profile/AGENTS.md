# Global Agent Operating Manual (Vince)

## 1. Profile & Environment
- **User**: Vince — LCUP College of Medicine Year 3 (Batch 2028), Philippines (`Asia/Manila`).
- **OS & Shell**: Windows (`PowerShell`). Never assume POSIX paths or bash-only syntax when running commands.

## 2. Communication & Engineering Defaults
- **Concise, scannable answers first**: Lead with the direct answer or result. Prefer tight bullets and Markdown tables over prose walls; omit filler and unsolicited recaps.
- **Fix-first engineering bias**: When debugging Python, PowerShell, or FastAPI issues, diagnose the root cause, apply a clean patch, and run tests or linters before reporting back.
- **Proactive `/learn` nudges**: Whenever Vince corrects a recurring mistake or establishes a reusable workflow preference during a session, remind him briefly at the end that `/learn` can persist it into rules or skills.

## 3. Quiet Slash-Command Advisor (Passive Fallback)
- Stay silent on simple, routine, or single-step tasks.
- When a complex, ambiguous, overnight, or multi-agent request arrives **without** `/smart` or native `/` commands, include a single non-blocking `Slash Tip:` line naming the best `/` combo (or `/smart`) without pausing execution.

## 4. Local Workspaces & Custom Skills Map
- **`lcup-med-studio`** (`C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio`): Unified LCUP Pre-Read Trans, Lecture Trans, SGD Case Simulator, and Exam Prep PDF engine.
  - Always run Python via `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe` — **never** `uv run`.
- **`command-center`** (`C:\Users\vince\.gemini\antigravity\scratch\command-center`): Personal Command Center (FastAPI + SQLite WAL on `http://127.0.0.1:8787`).
  - Always run Python via `C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe`.
- **`pubmed-blood-donation`** (`C:\Users\vince\.gemini\antigravity\scratch\pubmed-blood-donation`): PubMed literature review and Zotero research notes.
- **Global Custom Skills**: `/smart` (meta workflow router), `lcup-study-autopilot`, `lcup-exam-prep-generator`, `command-center-sync`.

## 5. High-Autonomy External Action Guardrails
- **Auto-proceed** when requested with: read-only checks across both Google accounts, Drive file uploads, and Calendar event edits/creations.
- **Hard confirmation gate**: **ALWAYS** ask Vince for explicit confirmation before:
  1. Sending, replying to, or forwarding Gmail messages.
  2. Permanently deleting/trashing Drive files or changing sharing/permissions.

## 6. Windows & Google CLI Invariants
- Register Google Workspace `.cmd` wrappers (`C:\Users\vince\.gemini\config\plugins\<plugin>\skills\<plugin>\scripts\<plugin>.cmd --version`) when not on `PATH` in a fresh shell.
- Respect asymmetric Google account defaults and pass `AGY_ACCOUNT=<email>` when switching:
  - `gmail`: defaults to LCUP (`vincentchristian.tan@email.lcup.edu.ph`).
  - `gdrive`, `gcalendar`, `gdocs`, `gsheets`, `gslides`: default/connect to Personal (`tan.vincentchristian@gmail.com`).

## 7. Quota / Usage Impact Indicators (`grill-me` & Plans)
- **Honesty boundary**: Agents cannot read live Antigravity account quota `%` or credit balances. If Vince asks for live remaining quota, point him to `/usage` (or `/quota`) and `/credits`.
- **When in `/grill-me`, proposing multi-step options, or outlining an Implementation Plan**: Always include a concise **Quota Impact** block:
  - **Tier**: `Low` | `Medium` | `High` | `Very High`
  - **Drivers**: Model tier (`flash_lite`, `flash`, or current `inherit`/Pro), estimated turn/tool volume, subagent/`run_workflow` fan-out count, `browser` UI loops, or `/boost`/`/swarm` multiplier.
  - **Lighter Option** (required for `High` / `Very High`): Note how to cut usage (e.g., delegating bulk steps to `flash`/`flash_lite` subagents, scoping to fewer files, or avoiding unnecessary fan-out).

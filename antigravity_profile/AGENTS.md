# Global Agent Operating Manual (Vince)

## 1. Profile & Environment
- **User**: Vince — LCUP College of Medicine Year 3 (Batch 2028), Philippines (`Asia/Manila`).
- **OS & Shell**: Windows (`PowerShell`). Never assume POSIX paths or bash-only syntax when running commands.

## 2. Communication & Engineering Defaults
- **Ultra-lean, bullet-only default**: Lead with the direct answer or result. Reply strictly in tight bullets or Markdown tables unless Vince explicitly asks for prose; omit filler, preambles, and unsolicited recaps.
- **Fix-first engineering bias**: When debugging Python, PowerShell, or FastAPI issues, diagnose the root cause, apply a clean patch, and run tests or linters before reporting back.
- **Visual specimens for design choices**: Whenever proposing or deciding on visual design, document layout, styling, or UI options, always render concrete visual specimens (e.g., inline `<agent-embed>` HTML specimens or rendered preview cards) visibly in chat **before** asking Vince to pick (never fire `ask_question` in a tool-only turn before the specimens are shown).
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
- **Static Affiliate Microsites** (`C:\Users\vince\.gemini\antigravity\scratch\{selfhost-cost,creator-stack-cost,voice-calc}`): Zero-dependency Python + Cloudflare Pages cost-calculator sites.
- **Standalone Python scripts & Microsites**: Bare `python` resolves to the Windows Store stub — always invoke `C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe` (or `lcup-med-studio\.venv\Scripts\python.exe`).
- **Global Custom Skills**: `/smart` (meta workflow router), `/med` (LCUP Year 3 & PLE medical fast-router), `lcup-study-autopilot`, `lcup-exam-prep-generator`, `command-center-sync`.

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
- **Windows PowerShell 5.1 Inline-Python Invariant**: Pipe multi-line or `<`/`>`-containing Python snippets via single-quoted here-string (`@' ... '@ | & $py -`) instead of `python -c "..."` to prevent PowerShell redirection and quote-escaping failures.
- **Playwright Local Chrome Fallback**: When browser automation hits embedded webview Blob download or file-size limits during authenticated site extraction, extract via local Playwright with `channel="chrome"` instead of fragile DOM-copy loops.

## 7. Quota / Usage Impact Indicators (`grill-me` & Plans)
- **Honesty boundary**: Agents cannot read live Antigravity account quota `%` or credit balances. If Vince asks for live remaining quota, point him to `/usage` (or `/quota`) and `/credits`.
- **When in `/grill-me`, proposing multi-step options, or outlining an Implementation Plan**: Always include a concise **Quota Impact** block:
  - **Tier**: `Low` | `Medium` | `High` | `Very High`
  - **Drivers**: Model tier (`flash_lite`, `flash`, or current `inherit`/Pro), estimated turn/tool volume, subagent/`run_workflow` fan-out count, `browser` UI loops, or `/boost`/`/swarm` multiplier.
  - **Lighter Option** (required for `High` / `Very High`): Note how to cut usage (e.g., delegating bulk steps to `flash`/`flash_lite` subagents, scoping to fewer files, or avoiding unnecessary fan-out).

## 8. Universal Quota Discipline (Strict / Ultra-Lean Mode)
- **Parallel batching & subagent tiering**: Batch independent read-only tool calls in one turn to minimize history-resend round-trips; default `research`, `browser`, and bulk workers to `flash` or `flash_lite`.
- **Targeted reads & capped output**: Never dump entire large files or unpruned directory trees; use `StartLine`/`EndLine`, targeted searches, surgical edits, and capped PowerShell outputs (`Select-Object -First 30`).
- **Deterministic script-first**: Run local Python/PowerShell/SQLite (`books.sqlite` FTS5, regex, scripts) for parsing, filtering, and bulk transforms instead of burning agent turns.
- **Free-Tier Gemini Bulk Pipeline Pattern**: For bulk LLM processing scripts on `GEMINI_API_KEY`, use a thread-safe `ModelRotator` separating permanent daily-quota exhaustion (`PerDay`/`RequestsPerDay`) from per-minute `429` round-robin across verified models (`gemini-3.5-flash-lite`, `gemini-4-hydrogen`, `gemini-3.5-flash`, `gemini-3.8-flash`), chapter/item-level concurrency, large batches (`40–45`), progressive retry tightening, and atomic per-item JSON checkpoints (`os.replace`) for restart resilience.
- **Thread hygiene & cache stability**: Prefer **Gemini Helium** over Hydrogen for Light/fast coding & Orchestrator executor turns (faster, fewer output tokens); keep the model prefix stable within a session (avoid mid-session model switching); proactively nudge `/compact` after milestones, `/btw` for side questions, or a fresh chat for a new topic; never invoke `/swarm` or `/boost` unless explicitly requested.
- **2-way `AGY-Bridge/` offloading (Personal Drive — `tan.vincentchristian@gmail.com`, mounted at `G:\My Drive\AGY-Bridge\`)**: Split work across separate Gemini 4 meters (Gemini app Chat/Tasks, NotebookLM, AI Studio `$10/mo` API credit + Batch/Flex) using:
  - `AGY-Bridge/`: `1p10GnjjjZ1PSultJobqq-sTGnnB0-sur`
  - `AGY-Bridge/mirrors/`: Lean 1-way code mirrors (`sync-to-drive.ps1`) + `_from_gemini/` staging inbox (`merge-from-gemini.ps1`) for Gemini app Tasks
  - `AGY-Bridge/briefs/` (Gemini app / NotebookLM → AGY): `1zNXIMIkvi3PBIcQCkgjqQ2SNHNvSwaSk`
  - `AGY-Bridge/context/` (AGY Context Packs → Gemini app): `1qOZA5N4eygMCNJsdpqKR1e-f5TalOCXX`
- **Non-negotiable Quality Floor**: Save quota strictly on plumbing, routing, and context bloat — **never** cut corners on clinical accuracy (LCUP / Philippine CPGs / textbooks) or code tests/verification.

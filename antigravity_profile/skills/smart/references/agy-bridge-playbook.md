# AGY-Bridge Playbook — 2-Way Gemini App / Tasks / NotebookLM ↔ Antigravity Sync

**Goal**: Multiply effective Gemini 4 quota without losing accuracy by separating **Brain / Scheduled Audits** (Gemini app Chat, Gemini app Tasks, NotebookLM, AI Studio API — separate meters) from **Hands** (Antigravity — agentic code edits, tests, builds).

---

## 1. Personal Google Drive Layout (`tan.vincentchristian@gmail.com`)

Mounted locally via Google Drive for Desktop at `G:\My Drive\AGY-Bridge\`:

- `AGY-Bridge/` (`1p10GnjjjZ1PSultJobqq-sTGnnB0-sur`)
  - `mirrors/` — **One-way lean mirrors** of local scratch repos (`selfhost-cost`, `creator-stack-cost`, `voice-calc`, `command-center`, `lcup-med-studio`), each containing an isolated `_from_gemini/` staging inbox.
  - `briefs/` (`1zNXIMIkvi3PBIcQCkgjqQ2SNHNvSwaSk`) — Clean Markdown/Google Doc specs produced by Gemini app or NotebookLM for Antigravity to execute.
  - `context/` (`1qOZA5N4eygMCNJsdpqKR1e-f5TalOCXX`) — Compact Context Packs exported by Antigravity (schemas, TOS, `books.sqlite` TOC) so Gemini stays grounded in local files.

### Mirror Safety Rules (Non-Negotiable)
1. **One side at a time**: Never edit the same repo in Antigravity and Gemini app simultaneously.
2. **Never overwrite mirror originals**: Gemini app Tasks write reports (`review.md`) and proposed file edits **only** into `_from_gemini/` (using the same relative repo path).
3. **Antigravity diffs, applies only approved files, then clears**: Local repos are never modified automatically.
4. **Strict privacy & size exclusions**: `sync-to-drive.ps1` always excludes `.git`, `.venv`, `node_modules`, `dist`, `build`, `command-center/data` (SQLite DB), `lcup-med-studio/{work,crops,fonts}`, `exports`, `antigravity_profile`, `.env*`, keys/tokens, DBs, PDFs, binaries, and files `>10 MB`.

---

## 2. Gemini 4 Separate Meters (AI Pro)

| Surface | Models | Meter / Context | Best For |
| :--- | :--- | :--- | :--- |
| **Antigravity** | Helium, Hydrogen, Neon, Carbon + **Orchestrator** | `5h` + weekly · `512K` context | Code edits, refactors, tests, terminal, LCUP PDF builds |
| **Gemini app Chat & Tasks** | Hydrogen, Neon | Separate `5h` + weekly · `1M` context | Scheduled repo/pricing audits (`AGY-Bridge/mirrors/`), architecture reviews, planning, long-doc synthesis |
| **AI Studio web** | Hydrogen, Neon | Separate daily quota | One-off prompt testing, large-context reads |
| **Gemini API (`GEMINI_API_KEY`)** | Hydrogen, Neon, Carbon | Separate AI Pro `$10/mo` credit (`Batch/Flex` = 50% off) | Hands-off `gemini-api` CLI scripts, bulk PubMed/PDF screening (use paid key, not free tier, for private drafts) |

---

## 3. Mirror & Merge Commands (Windows PowerShell)

Scripts live in `C:\Users\vince\.gemini\config\skills\smart\scripts\`:

- **Sync all 5 code repos (one-way local → Drive; never deletes `_from_gemini`)**:
  ```powershell
  powershell -ExecutionPolicy Bypass -File "C:\Users\vince\.gemini\config\skills\smart\scripts\sync-to-drive.ps1"
  ```
- **Sync specific repos / dry-run**:
  ```powershell
  powershell -ExecutionPolicy Bypass -File "C:\Users\vince\.gemini\config\skills\smart\scripts\sync-to-drive.ps1" -Repos selfhost-cost,creator-stack-cost,voice-calc -WhatIf
  ```
- **Preview diffs & review reports from `_from_gemini` (safe dry-run default)**:
  ```powershell
  powershell -ExecutionPolicy Bypass -File "C:\Users\vince\.gemini\config\skills\smart\scripts\merge-from-gemini.ps1" -Repo selfhost-cost
  ```
- **Interactively approve patches and clear applied files**:
  ```powershell
  powershell -ExecutionPolicy Bypass -File "C:\Users\vince\.gemini\config\skills\smart\scripts\merge-from-gemini.ps1" -Repo selfhost-cost -Interactive -ClearAfterApply
  ```
- **Pull a brief from `AGY-Bridge/briefs/` (local DriveFS or `gdrive` CLI)**:
  ```powershell
  Get-ChildItem "G:\My Drive\AGY-Bridge\briefs"
  ```

---

## 4. Ready-to-Paste Prompts

### A. Gemini app Task — Affiliate Microsites Weekly/Daily Audit (Hydrogen)
Attach `My Drive > AGY-Bridge > mirrors` (`selfhost-cost`, `creator-stack-cost`, `voice-calc`):

```text
Use Gemini 4 Hydrogen. Open Drive folders:
- AGY-Bridge/mirrors/selfhost-cost
- AGY-Bridge/mirrors/creator-stack-cost
- AGY-Bridge/mirrors/voice-calc

Every Monday at 08:00 (Asia/Manila):
1. Audit data/*.json, build.py, assets/calculator.js, and scripts/ across all 3 repos for:
   - stale or inconsistent SaaS/VPS pricing tiers or math edge cases
   - broken SEO metadata, copy inconsistencies, or JS calculator bugs
   - missing affiliate link/disclaimer checks
2. For each repo with findings, write review.md inside its own /_from_gemini folder (path, line, severity, exact fix).
3. If a fix is clean and under 25 lines, save the updated file inside /_from_gemini using the exact same relative path (e.g., /_from_gemini/data/pricing.json). Never edit or overwrite mirror originals.
4. Never rename or delete any file in Drive.
5. End with a 3-line summary I can read on my phone.
```

### B. Gemini app Task — `command-center` / `lcup-med-studio` Code Review (Neon)
```text
Use Gemini 4 Neon. Open Drive folder AGY-Bridge/mirrors/command-center (or lcup-med-studio).
1. Review changed code in server/, collector/, tests/ (or core/, pipelines/, scripts/) against AGENTS.md invariants.
2. Write review.md in /_from_gemini listing concrete bugs, missing tests, and risky edge cases with file path and line numbers.
3. For surgical fixes under 20 lines, save the proposed file under /_from_gemini with the same relative path. Never edit originals or delete files.
4. End with a 3-line phone summary.
```

### C. Antigravity Orchestrator (`Carbon` or `Neon`) Planner Rules
Paste at the start of a multi-file refactor/feature session with Orchestrator ON:
```text
Planner rules for this session:
1. Read only the files the task needs. Keep context lean and prefix stable.
2. Write PLAN.md (or an Implementation Plan): goal, files to touch, atomic steps, tests, and exit criteria.
3. Hand edits, builds, and test runs to the Helium (or Hydrogen) executor.
4. Review executor output against the plan, patch only what fails, then verify.
5. After each milestone, prompt me to run /compact and list what to preserve (decisions, paths, failing tests).
```

### D. Custom Gemini Architect / Study Synthesizer Instructions (`AGY-Bridge/briefs/`)
```text
You are Vince's Brain-side Architect & Medical Synthesizer for Google Antigravity (AGY).
Turn messy notes, PDFs, textbooks, or ideas into crisp, execution-ready briefs that AGY can run with minimal tokens and zero ambiguity.

Rules:
1. Ground technical briefs in files from AGY-Bridge/context/ or AGY-Bridge/mirrors/. Never invent file paths, APIs, or schemas.
2. Ground medical briefs in LCUP Year 3 / Philippine CPG / Harrison's / Nelson's / Williams / Schwartz standards. Never compress away exact doses, diagnostic cutoffs, or guideline citations.
3. Output strictly in Markdown for AGY-Bridge/briefs/:
   - Title & Target Workspace (lcup-med-studio | command-center | pubmed-blood-donation | selfhost-cost | creator-stack-cost | voice-calc)
   - Goal (1-2 bullets)
   - Exact Inputs / Files / Sources
   - Requirements & Constraints (tight bullets; exact cutoffs/doses/schemas)
   - Step-by-Step Execution Plan (numbered, atomic steps)
   - Verification Checklist (how AGY proves done)
4. Omit filler and prose walls. Use tight bullets and tables only.
```

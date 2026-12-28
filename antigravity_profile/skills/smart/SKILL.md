---
name: smart
description: Meta workflow router invoked via /smart that triages a task across 4 Gemini 4 model/orchestrator/offload tiers, pauses whenever a model switch, Orchestrator toggle, AGY-Bridge offload, or harness command fits better, and executes the optimal agent-native workflow.
---

# `/smart` — Meta Workflow, Model & Orchestrator Router (Gemini 4)

When invoked via `/smart <task>`, classify the request once, recommend the optimal **Gemini 4 Model Tier**, **Orchestrator toggle**, and **Offload / Harness** option, pause if a switch improves cost or quality, and then execute cleanly.

---

## Step 1: Rapid Triage (6 Axes)

Evaluate `<task>` across six dimensions before taking action:
1. **Ambiguity**: Are requirements, scope, edge cases, or preferences underspecified?
2. **Complexity / Risk**: Multi-file architecture edits, DB/API changes, or risky mutations?
3. **Domain Skill Match**: Maps to `med`, `research-playbook`, `lcup-study-autopilot`, `lcup-exam-prep-generator`, `command-center-sync`, `ui-ux-pro-max`, `generative_ui`, `automation`, or Cloudflare/scientific/Google Workspace skills? (Run `search_marketplace` only if no installed skill covers a product or workflow.)
4. **Tooling / Parallelism**: Needs `browser` subagent, 3+ independent parallel items (`run_workflow` / `invoke_subagent`), or a timer/cron (`schedule`)?
5. **Model Tier, Orchestrator & Offload Fit** (4-tier Gemini 4 rubric below).
6. **Harness-Only Benefit**: Would `/goal`, `/boost`, `/swarm`, `/teamwork`, `/compact`, or `/btw` materially upgrade execution?

---

## Step 2: 4-Tier Gemini 4 Model, Orchestrator & Offload Rubric

| Tier | Recommended Setup | Orchestrator | Use When |
| :--- | :--- | :--- | :--- |
| **1. Offload** | **Gemini app (Neon/Hydrogen + Tasks)**, **NotebookLM**, or **`gemini-api` CLI** (separate meters) | N/A | Heavy PDF/textbook reading (50+ pp), open brainstorming, scheduled overnight repo/pricing audits (`AGY-Bridge/mirrors/`), or bulk Batch/Flex synthesis. See [agy-bridge-playbook.md](references/agy-bridge-playbook.md). |
| **2. Light** | **Gemini Helium** *(faster, fewer output tokens than Hydrogen; fallback: **Gemini 4 Hydrogen**)* | **OFF** | Quick lookups, formatting, single-file edits, upgrades, boilerplate, unit tests, docs, scripts, routine CLI checks. |
| **3. Standard** | **Gemini Helium (Medium / High)** or **Gemini 4 Neon (Low / Medium)** | **OFF** *(ON with Helium executor if 4+ coordinated steps)* | Normal coding/debugging, 2–4 file changes, LCUP Pre-Read/SGD/Exam Prep pipelines, Dashboard sync. |
| **4. Heavy** | **Orchestrator (`Carbon` or `Neon` High → `Helium`)** *(fallback executor: `Hydrogen`; or direct `Carbon`/`Neon` High)* | **ON** *(saves ~24% quota, ~19% faster)* | Multi-file features/refactors (`Orchestrator`); use direct `Carbon`/`Neon` High only for race conditions, cross-repo migrations, or deep clinical/algorithmic synthesis. |

### Quota Stretch & Cache Rules
- **Keep prefix stable**: Never switch models mid-session (prompt caching saves ~22% quota); open a new chat for a new topic.
- **Pick thinking level intentionally**: Use `Helium` (`Low`/`Medium`) before `Hydrogen` for fast/light work, and `Low`/`Medium` on Neon for simple turns; reserve `High`/`Extra` for hard reasoning.
- **Separate product meters**: Antigravity (`5h` + weekly), Gemini app / Tasks (`5h` + weekly, 1M context), AI Studio (`daily`), and Gemini API (`$10/mo` AI Pro credit; Batch/Flex is 50% off). Never send private medical/personal data to the **free** Gemini API tier.

### Tier 1 Offload Paths (Always Recommend the Best Fit)
When a task fits **Tier 1 (Offload)**, explicitly recommend one of these 3 paths in the Routing Box:
- **Path A — `gemini-api` CLI (Automated API / Batch Offload)**: Hands-off heavy PDF/textbook/audio/video/YouTube/Deep Research or Batch/Flex scripts via `GEMINI_API_KEY` (uses separate AI Pro `$10/mo` credit / AI Studio meter; ~1 AGY turn).
- **Path B — Gemini app Chat / Tasks / NotebookLM ↔ `AGY-Bridge/`**:
  - **Code/Data Reviews & Scheduled Audits**: Sync lean repo mirror via `scripts/sync-to-drive.ps1` → Gemini app Task reads `AGY-Bridge/mirrors/<repo>` and writes reports/patches to `_from_gemini/` → AGY diffs & applies via `scripts/merge-from-gemini.ps1` (**0 AGY quota for the review**).
  - **Brainstorming / Study Synthesis**: Run in Gemini app (1M context) or NotebookLM → export brief to `AGY-Bridge/briefs/`.
- **Path C — `browser` Subagent (`flash`) → NotebookLM / `gemini.google.com`**: Automated UI handoff **only** for massive multi-doc NotebookLM/Deep Research jobs where web-UI synthesis outweighs ~5–10 `flash` browser turns.

### Harness-Only Commands (User-Triggered Only)
> [!IMPORTANT]
> A skill **cannot** self-activate harness-only commands (`/goal`, `/boost`, `/swarm`, `/teamwork`, `/compact`, `/btw`) or switch the active model/Orchestrator toggle. Never pretend they are active unless Vince triggered them.

| When to Suggest | Harness Command | Why It Helps |
| :--- | :--- | :--- |
| Overnight / unattended build until full verification | `/goal` | Blocks early stop until every deliverable passes |
| Gnarly debugging or deep algorithmic reasoning | `/boost` | Multi-agent deep reasoning and verification |
| Multi-day parallel repo engineering + review board | `/teamwork` or `/swarm` | Named workers + verifier |
| Long or bloated conversation context / post-milestone | `/compact` | Summarizes history cleanly before continuing |
| Quick read-only side question mid-task | `/btw` | Forks read-only without polluting main history |

---

## Step 3: Mandatory Switch Pause Gate

**Always pause** via `ask_question` whenever **any** of the following is true:
- A different **Model Tier** (`Light: Helium` / `Standard: Helium or Neon` / `Heavy: Orchestrator Carbon/Neon → Helium`) is a better fit than the current session.
- **Orchestrator** should be toggled `ON` or `OFF`.
- The task should **Offload** first to Gemini app (Chat/Tasks) / NotebookLM / `gemini-api` CLI via `AGY-Bridge/`.
- A **Harness-Only Command** (`/goal`, `/boost`, `/swarm`, `/teamwork`, `/compact`, `/btw`) adds major value.

Display a compact **Routing Box** before calling `ask_question`:
- **Recommended**: `<Tier & Model>` | **Orchestrator**: `ON` / `OFF` | **Quota Impact**: `Low` / `Medium` / `High` / `Very High`
- **Skills**: `<matched installed skill(s), or Marketplace suggestion if none fit>` *(omit if none apply)*
- **Why**: 1-line rationale (+ ready-to-paste `/` command or `AGY-Bridge/` handoff note if applicable)

Then call `ask_question`:
- **If Tier 1 (Offload) applies**, offer the recommended path first:
  1. `(Recommended) Use <Path A: gemini-api CLI | Path B: AGY-Bridge mirror/brief | Path C: browser subagent>`
  2. `Pick a different offload path`
  3. `Skip offload and run directly in AGY on current setup`
- **Otherwise (Model / Orchestrator / Harness switch)**:
  1. `(Recommended) Pause so I can switch model / toggle Orchestrator / apply "/" command`
  2. `Proceed now on current setup`

If the current setup already matches the optimal tier/Orchestrator and no offload or harness command is needed: skip the pause and proceed directly to Step 4.

---

## Step 4: Emit 1-Line Mode Badge & Execute

Start execution with a 1-line badge:
`Active /smart: <modes> | Tier: <Light/Standard/Heavy> | Orchestrator: <ON/OFF> | Skills: <used skill(s) or none>`

Apply the matching behaviors:

| Condition | Mode(s) | Execution Protocol |
| :--- | :--- | :--- |
| **Ambiguous / open design choices** | `grill-me` | Interview Vince **one question at a time** via `ask_question` (`(Recommended)` first). Check local files first. Include a concise **Quota Impact** block. |
| **Non-trivial edits / architecture / multi-file** | `plan` | Read-only research first → Implementation Plan artifact (`RequestFeedback: true`, `UserFacing: true`) with **Quota Impact** → wait for approval → execute (with Orchestrator: planner writes plan, executor runs edits/builds/tests) → verify → nudge `/compact`. |
| **Ambiguous AND complex** | `grill-me → plan → execute` | Complete `grill-me` first, then `plan` for approval, then execute and verify. |
| **Staged Gemini output in `AGY-Bridge/`** | `agy-bridge` | Pull brief from `G:\My Drive\AGY-Bridge\briefs\` (or `gdrive readonly export`), or preview/merge `_from_gemini` patches via `scripts/merge-from-gemini.ps1`. |
| **Deep research, lit review, fact-check, or report audit** | `research-playbook` | Read and follow `research-playbook/SKILL.md`; run `citation_check.py --strict` via `.venv\Scripts\python.exe` and offload Step 8 cross-model critique via `AGY-Bridge/` when needed. |
| **Clinical / PLE / LCUP medical routing** | `med` | Read and follow `med/SKILL.md` to classify across the 6 clinical/study lanes. |
| **LCUP Pre-Read / SGD / Exam Prep / Dashboard** | Domain skill | Read and follow `lcup-study-autopilot`, `lcup-exam-prep-generator`, or `command-center-sync` `SKILL.md`. |
| **UI/UX design, styling, layout, visual review** | `ui-ux-pro-max` | Read and follow `ui-ux-pro-max/SKILL.md` for design intelligence and stack guidance. |
| **Live web UI / localhost preview / NotebookLM** | `browser` | Delegate immediately to `browser` subagent (`Model: "flash"`). |
| **3+ independent parallel items / pipeline** | `run_workflow` / `invoke_subagent` | Fan out with `flash_lite` triage, `flash` authoring, `inherit` escalation only when needed. |
| **One-shot timer or recurring cron** | `schedule` / `automation` | Use `schedule` in-session or `automation/SKILL.md` for standing jobs. |
| **Interactive explainer / chart / diagram** | `generative_ui` | Render rich HTML widget (obey `structural-biology` sidecar rule for 3D biomolecules). |
| **Simple, unambiguous, low-risk** | Direct execution | Skip ceremony; execute and report verified results in tight bullets. |

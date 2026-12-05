---
name: smart
description: Meta workflow router invoked via /smart that analyzes a task, auto-applies the right agent-native modes (grill-me interview, plan-and-approval workflow, browser delegation, run_workflow fan-out, scheduling, generative UI, or Vince's LCUP/Command Center skills), and surfaces an honest copy-paste harness upgrade whenever /goal, /boost, /swarm, /teamwork, /compact, or /btw fits.
---

# `/smart` — Meta Workflow Router

When invoked via `/smart <task>`, classify the request once, auto-apply the optimal **agent-native** workflows immediately, and stay strictly honest about **harness-only** slash commands that only the user can trigger.

---

## Step 1: Rapid Triage (5 Axes)

Evaluate `<task>` across five dimensions before taking action:
1. **Ambiguity**: Are requirements, scope, edge cases, or preferences underspecified?
2. **Complexity / Risk**: Does it involve multi-file architecture edits, DB/API changes, or risky mutations?
3. **Domain Skill Match**: Does it map to `lcup-study-autopilot`, `lcup-exam-prep-generator`, `command-center-sync`, `generative_ui`, `automation`, or scientific/Google Workspace skills?
4. **Tooling / Parallelism**: Does it need a live browser (`browser` subagent), 3+ independent parallel items (`run_workflow` / `invoke_subagent`), or a timer/cron (`schedule`)?
5. **Harness-Only Benefit**: Would a harness-level mode materially upgrade execution?

---

## Step 2: Honest Harness-Only Upgrade Check

> [!IMPORTANT]
> A skill **cannot** self-activate harness-only commands (`/goal`, `/boost`, `/swarm`, `/teamwork`, `/compact`, `/btw`). Never pretend those modes are active unless the user explicitly typed them.

Check if any harness-only command clearly fits `<task>`:

| When to Suggest | Harness Command | Why It Helps |
| :--- | :--- | :--- |
| Long-running / overnight unattended build until full verification | `/goal` | Blocks early stop until every deliverable is verified complete |
| Gnarly debugging, race conditions, or deep algorithmic reasoning | `/boost` | Multi-agent deep reasoning and verification |
| Multi-day parallel repo engineering or structured review board | `/teamwork` or `/swarm` | Coordinates named workers and a verifier |
| Conversation context is long or bloated | `/compact` | Summarizes history cleanly before continuing |
| Quick read-only side question mid-task | `/btw` | Forks read-only without polluting main history |

If **yes** (a harness-only command adds major value):
- Show a compact **Harness Upgrade Box** with the exact ready-to-paste prompt (for example: `/plan /goal <refined prompt>` or `/grill-me /plan /goal <refined prompt>`) and a 1-line **Quota Impact** tag (e.g., `High — multi-agent /boost` or `Medium-High — unattended /goal loop`).
- Use `ask_question` with two options before starting heavy work:
  1. `(Recommended) Proceed now using agent-native modes`
  2. `Pause so I can re-send with the copy-paste "/" command`

If **no** (agent-native modes cover the task completely): skip this step and proceed directly to Step 3.

---

## Step 3: Emit 1-Line Mode Badge & Execute

Always start your action/response with a concise 1-line mode badge showing exactly what `/smart` activated, e.g.:
`Active /smart modes: grill-me → plan` or `Active /smart modes: lcup-study-autopilot`

Apply the matching behaviors from the routing table below:

| Condition | Mode(s) Applied | Exact Execution Protocol |
| :--- | :--- | :--- |
| **Ambiguous / open design choices** | `grill-me` | Interview Vince **one question at a time** via `ask_question` with `(Recommended)` first. Check local files/code first instead of asking avoidable questions. When options differ in compute/tool cost, tag them with a brief **Quota Impact** (`Low` / `Medium` / `High` / `Very High`). |
| **Non-trivial edits / architecture / multi-file change** | `plan` | Perform read-only research first → present a detailed Implementation Plan artifact (`RequestFeedback: true`, `UserFacing: true`) including a **Quota Impact** section (Tier, Drivers, and Lighter Option if `High`/`Very High`) → wait for explicit approval → execute → verify → create Walkthrough artifact. |
| **Ambiguous AND complex** | `grill-me → plan → execute` | Complete the `grill-me` interview first, then draft the `plan` for approval, then execute and verify. |
| **LCUP Pre-Read / SGD / Exam Prep / Dashboard sync** | Domain skill | Read and follow `lcup-study-autopilot`, `lcup-exam-prep-generator`, or `command-center-sync` `SKILL.md` directly. |
| **Live web UI / localhost preview / NotebookLM** | `browser` | Delegate immediately to the `browser` subagent (`Model: "flash"`). Do not curl/scrape UI pages from shell. |
| **3+ independent parallel items / staged agent pipeline** | `run_workflow` / `invoke_subagent` | Fan out cleanly with isolated outputs per worker (`flash_lite` triage, `flash` authoring, `inherit` escalation). |
| **One-shot timer or recurring cron job** | `schedule` / `automation` | Use `schedule` for in-session timers/crons or read `automation/SKILL.md` for standing background jobs. |
| **Interactive explainer / chart / diagram** | `generative_ui` | Render rich HTML widget (for 3D biomolecules, obey the `structural-biology` sidecar viewer priority rule). |
| **Simple, unambiguous, low-risk task** | Direct execution | Skip interview and planning ceremony; execute directly and report verified results concisely. |

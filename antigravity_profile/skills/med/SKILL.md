---
name: med
description: LCUP College of Medicine Year 3 & PLE fast-router invoked via /med that classifies medical requests into 6 clinical/study lanes (Quick Clinical Q&A, PLE Drill, Pre-Read/SGD, Lecture Trans, Exam Prep TOS, or Heavy Synthesis Offload), applies model/offload gating, and dispatches directly to the right LCUP Med Studio pipeline or books.sqlite/CPG lookup.
---

# `/med` — LCUP Year 3 & PLE Medical Fast-Router

When invoked via `/med <request>`, skip generic software triage, classify directly into one of the **6 Medical Lanes**, pause only if a model/offload switch materially helps (unless `--go` is passed), and execute with full LCUP Year 3 / Philippine CPG rigor.

---

## Inline Flags (Optional)
- `--go` — Skip the switch/offload pause gate and execute immediately on the current setup.
- `--offload` — Force Tier 1 Offload (Path A `gemini-api` CLI or Path B NotebookLM / Gem → `AGY-Bridge/briefs/`).
- `--local` — Keep generated PDFs local (`upload: false`).
- `--trans` | `--sgd` | `--both` — Explicitly set Study Autopilot mode.

---

## Step 1: Classify Into 1 of 6 Medical Lanes

| Lane | Recommended Tier | Orchestrator | Dispatch Target |
| :--- | :--- | :--- | :--- |
| **1. Quick Clinical / PLE Q&A** | **Light** (Flash / Low) | **OFF** | Local `books.sqlite` FTS5 (`core/book_index.py`) + PH/Intl CPG verification → tight clinical bullets/tables. |
| **2. PLE / Vignette Drill** | **Light** (Flash / Low) | **OFF** | Spoiler-free LCUP/PLE-style vignette or rapid-fire MCQs; reveal concise rationales + distractor exclusions on answer. |
| **3. Pre-Read Trans / SGD** | **Standard** (Medium) | **OFF** | Read `lcup-study-autopilot/SKILL.md` → run `run_study_workflow.py` (`mode: "trans" | "sgd" | "both"`). |
| **4. Lecture Trans** | **Standard** (Medium) | **OFF** | Read `lcup-med-studio/AGENTS.md` → run `pipelines/lecture_trans/run_lecture_workflow.py` on lecture PDF/PPTX/audio. |
| **5. Exam Prep (TOS)** | **Standard** (Medium) | **OFF** *(ON only for multi-subject batch)* | Read `lcup-exam-prep-generator/SKILL.md` → `bootstrap_run.py` → `run_exam_prep_workflow.py`. |
| **6. Heavy Reading / Synthesis** | **Offload** (Tier 1) | N/A | **Path A** (`gemini-api` CLI) for hands-off PDF/audio/YouTube synthesis, or **Path B** (NotebookLM / Gem → `AGY-Bridge/briefs/`) for 0-AGY-quota multi-chapter synthesis. |

---

## Step 2: Switch Pause Gate (Skip If `--go` Or Already Optimal)

Pause via `ask_question` **only** when a different model tier, Orchestrator toggle, or Tier 1 Offload materially improves cost or quality (and `--go` was not passed).

Display a compact **Med Routing Box** first:
- **Lane**: `<1–6>` | **Recommended**: `<Tier>` | **Orchestrator**: `ON` / `OFF` | **Quota Impact**: `Low` / `Medium` / `High`
- **Why**: 1-line rationale (+ offload path or exact pipeline target)

Then call `ask_question`:
- **If Lane 6 (Offload)**:
  1. `(Recommended) Offload via <Path A: gemini-api CLI | Path B: NotebookLM/Gem -> AGY-Bridge>`
  2. `Skip offload and run directly in AGY on current setup`
- **Otherwise (Model / Orchestrator switch)**:
  1. `(Recommended) Pause so I can switch model / toggle Orchestrator`
  2. `Proceed now on current setup`

If the current setup already matches the lane (or `--go` is present), skip the pause and proceed directly to Step 3.

---

## Step 3: Emit 1-Line Mode Badge & Execute

Start execution with:
`Active /med: <Lane> | Tier: <Offload/Light/Standard/Heavy> | Orchestrator: <ON/OFF>`

### Lane Execution Rules
- **Lane 1 (Quick Clinical / PLE Q&A)**:
  - Query local `books.sqlite` first when a textbook citation/cutoff/table is needed:
    ```powershell
    $Py = "C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe"
    & $Py "C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\core\book_index.py" search "<query>"
    ```
  - Lead with discriminating features, diagnostic criteria, exact cutoffs, first-line regimens/doses, and board pearls in tight bullets or a Markdown comparison table.
- **Lane 2 (PLE / Vignette Drill)**:
  - Present 1 vignette or a batch of 5–10 numbered MCQs **spoiler-free** (no answers shown until Vince replies).
  - After Vince answers, return a compact key: correct option, 1-line clinical rationale, and 1-line why key distractors fail.
- **Lane 3 (Pre-Read / SGD)**, **Lane 4 (Lecture Trans)**, **Lane 5 (Exam Prep TOS)**:
  - Always use `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe` (**never** `uv run`).
  - Follow the full skill/bridge protocol (`lcup-study-autopilot`, `lcup-med-studio/AGENTS.md`, or `lcup-exam-prep-generator`), including visual QA spot-checks before upload.
- **Lane 6 (Heavy Synthesis Offload)**:
  - Follow [agy-bridge-playbook.md](../smart/references/agy-bridge-playbook.md) — pull finished briefs from `AGY-Bridge/briefs/` (`1zNXIMIkvi3PBIcQCkgjqQ2SNHNvSwaSk`) or run `gemini-api` CLI for direct PDF/audio/YouTube synthesis.

---

## Non-Negotiable Clinical Invariants (All Lanes)
- **Guideline Priority**: Philippine CPGs first (DOH, PCP, PSMID, PHA, PCCP, PSN, PCEDM, PPS, PIDSP, PCS, PSGS, POGS, SGOP, PPA, PAO) + major international CPGs (WHO, AHA/ACC, ESC, KDIGO, GINA, GOLD, ADA, IDSA, ACOG, FIGO, AAP, APA, AAO) + indexed canonical textbooks (*Harrison's 22E*, *Nelson 22E*, *Schwartz's 11E*, *Williams 26E*, *Kaplan & Sadock 11E*, *Robbins 11E*, *Katzung 16E*, *Bates' 13E*, *Henry's 24E*, *Platinum* series).
- **Source Honesty & Lecturer Deltas**: Never fabricate cutoffs, doses, or citations. If an LCUP lecturer rule differs from current CPGs, preserve and label both clearly (*LCUP lecturer rule* vs. *current CPG*).
- **Controlled Medical English**: Always write `units` (not `U`), `once daily` (not `QD`), `every other day` (not `QOD`), `morphine sulfate` / `magnesium sulfate` (not `MS`), and `right eye` / `left eye` / `both eyes` (not `OD`/`OS`/`OU`).

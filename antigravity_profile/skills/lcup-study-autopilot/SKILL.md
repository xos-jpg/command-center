---
name: lcup-study-autopilot
description: >-
  Generate LCUP College of Medicine Year 3 Pre-Read Transes (unified with LCUP Med Studio)
  and Spoiler-Free SGD Case Simulators (paper cases, structured guide questions, pathophys-grounded
  differentials, Harrison-style concept maps, complete topic pathology matrix, and textbook-cropped
  or Harrison-style official diagnostic algorithms) on demand or via daily calendar automation,
  grounded in the locally indexed Drive textbook library and latest official Philippine/international CPGs.
---

# LCUP Study Autopilot

Generate **Pre-Read Transes** and **SGD Case Simulators** for any **LCUP College of Medicine (Year 3)** subject and topic in **under 10 minutes**, powered by the unified monorepo at `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio`, your locally indexed Drive textbook library (`work/book_index/books.sqlite`), and official Philippine/international Clinical Practice Guidelines (CPGs).

> [!IMPORTANT]
> Always execute Python scripts using the unified offline environment:
> `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe`

## Unified Shared Engine

Typography (`Inter` `8.0pt / 1.30`, `Source Serif 4`, variable weights), subject color palettes, `1pt` right-column border anti-clipping, `4+` column wide tables, automatic `<= 5`-line trailing orphan-page pull-back, strict brevity audits, Chrome CDP rendering, and Windows toast alerts live in `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\core\`.

## Algorithms, Flowcharts & Harrison's 22E Visual Style

- **Textbook-Crop-First (Official Diagnostic/Management Algorithms & Pre-Read Flowcharts):** Always prefer `core/book_index.py search-figures` and `figure_id` auto-cropping (`box_confidence >= 0.75`) first before `render-figure-candidates` -> manual `[x1, y1, x2, y2]` box -> `crop-book-figure` at 260 DPI, then typeset a crisp Harrison-style HTML caption (`FIGURE X.` condensed bold sans-serif lead + Source Serif legend + italic citation) below it.
- **Deterministic Branching Concept Maps & 1-Page Synthesis Sheet (`core/concept_map.py`):** Per-case SGD Concept Maps (`sgd_cases.json`), optional inline body Concept Maps (`<div class="concept-map-ref" data-src="concept_maps/cm_01.json"></div>`), and the dedicated **1-Page Topic Synthesis & Rapid Recall Sheet** (`trans_summary.json` — Master Concept Map + 2×2 Rapid-Recall Grid) in both Pre-Read Transes and Lecture Transes are compiled deterministically into top-to-bottom Pathophysiology-to-Manifestation cascades using Extended Harrison's 22E grammar: flat ice-blue `#CEE4F2` canvas, sharp 90° boxes with `#75848F` hard offset shadows, 4 semantic fills (Amber `#FEF3C7` Triggers, White `#FFFFFF` Mechanisms, Mint `#D8F3EC` Patient Findings, Pink `#F7D6DF` Therapy Targets), Dual Side-Rail therapy docking with crimson `⊣` inhibition T-bars and teal `→` support arrows, dashed feedback gutters, and 3 subject-adaptive presets (`clinical`, `psychiatry`, `forensic`).
- **Harrison's 22E Fallback Algorithm SVG Style:** Generate a hand-authored vector SVG (`HARRISON_SVG_STYLE_RULES`) only as fallback for Official Diagnostic Algorithms (`sgd_algorithm.svg`) when no relevant figure exists in the indexed textbooks.

## Formatting & Brevity Standards

- **Lossless 2-Line Bullet Rule (All 3 Levels):** Keep **every bullet <= 2 rendered lines** (`<= 105` chars L1 / `96` L2 / `88` L3) by **splitting multi-clause points into nested child bullets (`disc` -> `circle` -> `square`) — NEVER by deleting clinical details, qualifiers, cutoffs, or caveats**. Uses unified `Inter` (`8.0pt`, `1.30` lh, `Source Serif 4` doc-title), solid `h2` nav bars (wrapping cleanly, zero ellipsis clipping), rich semantic callout boxes, and subject-tinted hairline tables.
- **4+ Column Tables:** Automatically promote to full A4 width (`column-span: all`) with clean word-boundary wrapping.
- **Figure Cropping & Pre-Upload QA Gate:** Crop artwork only (strip slide text/margins; no stray edge letters) and follow the 3-tier obscured-slide fallback (clean raster/textbook crop -> crisp labeled vector SVG -> never ship bubble-colliding screenshots). Use `.fig-grid-2` for 2-up landscape grids, number `<figcaption>` sequentially (`Figure 1..N`), clear `bullet_over2lines_count` to `0`, and inspect `crops_verify_sheet.jpg` + `qa_preview.jpg` (+ `flagged_pages` only) before Drive upload.
- **Auto-Parallelization:** Multi-topic Study Autopilot requests can be auto-parallelized with `run_workflow` (`parallel()` over topics), and multi-chunk / batch Lecture Trans jobs use `pipelines/lecture_trans/run_lecture_workflow.py` (or `batch_build.py` for local parallel Chrome builds).
- **Metadata-Free Headers & References:** Both Pre-Read Transes and SGD Case Simulators omit `.doc-meta` (`LECTURER: ...`) from their headers; full textbook/CPG citations appear in a cleaned, deduplicated numbered `References` section at the end of both PDFs.
- **SGD Structure:** Spoiler-free cases use **Heading 1 (`<h2>`)** directly with no redundant wrapper heading; the Answer Key starts on a fresh page with a full-width Title Header (`Rationalizations and Algorithms`).

## On-Demand Workflow (Single Topic)

When the user asks for a **Pre-Read Trans**, **SGD Simulator**, or **both** for a specific topic:

1. **Run `run_workflow` on `run_study_workflow.py`** (fast parallel path):
   - `ScriptPath`: `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\pipelines\study_autopilot\run_study_workflow.py`
   - `Args`:
     ```json
     {
       "subject": "<LCUP Subject, e.g. Medicine II>",
       "topic": "<Topic Title, e.g. Heart Failure>",
       "mode": "both",
       "upload": true
     }
     ```
     (`mode` can be `"both"`, `"trans"`, or `"sgd"`; set `"upload": false` if user only wants local PDFs).
2. **Missing-Book Surfacing (Interactive Only):**
   - Check `coverage_status` and `missing_books` in the workflow return JSON.
   - If `coverage_status` is `MISSING_PRIMARY_BOOK` or `PARTIAL`, inform the user which recommended textbook/edition is missing from their Drive (already supplemented automatically with official PH/international CPGs) and ask if they plan to add it to Drive.
3. **Spot-Check QA & Deliver:**
   - Read 1-2 QA JPGs from `<run_dir>/qa/` via `read_file` to verify Page 1 (TOC + Study Objectives + 5-MCQ Pre-Test), body formatting, cropped textbook figures, and Harrison-style SVGs.
   - Return clickable `file://` links to the local PDFs and Google Drive URLs (`VT/01_Med_YL3/<Subject>/01_Pre-Read Transes/` and `VT/01_Med_YL3/<Subject>/03_SGD Simulator/`).

## Textbook Library Maintenance

Whenever you upload new textbooks to any of your configured Drive book folders, run:
```powershell
$Py = "C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe"
$Studio = "C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio"
& $Py "$Studio\core\book_index.py" sync-books
```
Inventory and missing-book tracking files:
- `work/book_index/BOOK_INVENTORY.md`
- `work/missing_books.md`

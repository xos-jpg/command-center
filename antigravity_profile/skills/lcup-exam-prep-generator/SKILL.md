---
name: lcup-exam-prep-generator
description: >-
  Generate LCUP College of Medicine Year 3 exam preparation packages based on a Table of Specifications (TOS)
  for any exam period (LE1, LE2, LE3, LE4, Finals). Produces strictly 2 PDF deliverables per subject:
  (1) Rapid Review PDF (cover with clickable 2-pass TOC, high-yield cramming study guide, and readable trans-formatted brief per TOS topic)
  and (2) LCUP-focused Question Bank compilation PDF scoured from both connected Google Drive accounts
  and optionally supplemented via NotebookLM ("REAP Reviewers" and "3rd Year Notebook"), styled with the
  unified LCUP Med Studio engine.
---

# LCUP Exam Prep Generator

Generate complete, TOS-grounded exam preparation packages for **LCUP College of Medicine (Year 3)** using the unified toolkit at `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\pipelines\exam_prep` and both connected Google Drive accounts.

> [!IMPORTANT]
> Always execute Python scripts using the unified offline environment:
> `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe`
> Never use `uv run` in sandboxed commands so offline dependencies (`pypdf`, `pymupdf`, `pillow`, `python-docx`, `python-pptx`) always resolve cleanly.

## Mandatory References

Read these references before generating clinical content, querying NotebookLM, or writing JSON/HTML payloads:
- [Writing, Clinical Integrity, and Audit Rules](./references/writing_and_integrity_rules.md)
- [NotebookLM Supplementary Sourcing Protocol](./references/notebooklm_protocol.md)
- [Input Schemas and HTML Fragment Rules](./references/schemas_and_examples.md)

## Parallel Subagent Fan-Out (Compute-Optimized Default Execution Pattern)

Default to parallel `self` subagent fan-out (`invoke_subagent`) with **tiered model routing** and **pre-LLM Python deduplication/OCR** to maximize quality while cutting token/compute cost by 70%+:
- **File isolation rule:** Every subagent writes exclusively to its assigned output file (`topics/<NN>_<slug>.html`, `batches/scanned_batch_<N>.json`, or `batches/annotated_batch_<N>.json`). Never let two subagents edit the same file. The main coordinator exclusively owns shared files (`tos.json`, `source_inventory.json`, `samplex_data.json`), batch merging, PDF builds, visual `read_file` verification, and Drive uploads.
- **Tiered model routing (3-tier):**
  - Default to `Model: "flash_lite"` for **born-digital MCQ parse triage** (`NEEDS_REVIEW` items with `scanned_pages_count == 0` and no `VISUAL_FIGURE_REFERENCED`), **Samplex Pass 1 compact-patch batches** (`batch_size=50`, `max_concurrent=10`, plain-text `topics/_digest/` files, zero `search_web`), and **targeted `NEEDS_REVIEW` scanned-page proofreading**.
  - Default to `Model: "flash"` for **1-page/readable trans HTML authoring** (Step 5), **Samplex Pass 2 escalation** (ONLY for `UNRESOLVED` items), **blurry/handwritten scan OCR proofreading**, and **opt-in NotebookLM browser lookups**.
  - Reserve `Model: "inherit"` ONLY for **exception escalation**: `OVERFLOW_FLAGGED` / `SPARSE` trans rewrites.
- **`run_workflow` fast path (preferred):** Invoke `run_workflow` on `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\pipelines\exam_prep\run_exam_prep_workflow.py` (`Args: {"run_dir": "<run_dir>", "layout_mode": "trans", "max_concurrent": 10}`) after `tos.json` (`"layout_mode": "trans"`) and `batches/skeleton_items.json` are ready. It executes Steps 3b (slice with `--include-indexed-reap --include-local-books`) + 5 + 6 + `flash_lite` pre-flight + 7 (`flash_lite` Pass 1 in waves of `max_concurrent=10` + `flash` Pass 2 ONLY for `UNRESOLVED` + automatic `verified_bank.json` indexing) + 8a in a single background workflow. Use manual `invoke_subagent` only as a fallback.
- **Pre-LLM Python work & persistent caches:** Run `drive_scour.py` (parallel live crawl + 6h shared Drive cache), `drive_scour.py download-batch` (parallel 6-worker download/export + `_drive_file_cache/`), `extract_sources.py inspect-dir` (single-call parallel inspection), `extract_sources.py index-reap` / `slice-topics --include-indexed-reap` (persistent cross-subject SHA-256 REAP inverted index in `work/_reap_index/` + parallel cached text extraction into 1 compact `<= 40,000`-char / `<= 750`-line packet per TOS topic so authors read it in **1 `read_file` call**), `samplex_bank.py index-exams` / `index-verified` (persistent `_samplex_bank/` inverted exam bank + `verified_bank.json` auto-reused by `samplex_prep.py split` for 0-token reuse of already-verified items), `extract_sources.py ocr-pages` (vectorized highlight detection + permanent SHA-256 `_ocr_cache/`) + `parse-mcqs` (zero-LLM MCQ skeleton), and `samplex_prep.py split --tos ... --batch-size 25` (auto-clusters exact + shuffled-choice verbatim twins, reuses `verified_bank.json`, sorts batches by topic, emits compact 1-line/item JSON + `batch_manifest.json`) *before* launching workers.
- **Single-turn worker discipline:**
  - Trans authors read ONLY their single `<= 40 KB` packet on Turn 1, write `topics/<NN>_<slug>.html` on Turn 2, and never call `run_command` or manually check 1-page fit (`build_trans_packet.py` handles density tiers and `--auto-fix`).
  - Samplex annotators read ONLY `raw_batch_XX.json` + the 1–2 relevant `topics/*.html` files listed in `batch_manifest.json`, emit **compact patch JSON** (`occurrence_id` + 8 annotation fields — no re-echoing stems/choices), cap `search_web` at `<= 1` parallel wave (`<= 4` queries), and never call `run_command`.
  - PDF builders (`build_trans_packet.py`, `build_samplex.py`) render through a persistent headless Chrome CDP daemon (`ChromeCDPClient`) with automatic CLI fallback (`--no-cdp` to disable).

## End-to-End Execution Runbook

### 1–3. 1-Command Bootstrap (`bootstrap_run.py`) & Establish `tos.json`
Collapse workspace init, `verified_bank.json` harvesting, Drive scour/download, source inspection, and deterministic MCQ/OCR extraction into **one command**:
```powershell
$Py = "C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe"
$Proj = "C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\pipelines\exam_prep"
& $Py "$Proj\bootstrap_run.py" --subject "<Subject>" --exam "<ExamTag>"
```
- Read ONLY `<run_dir>\bootstrap_summary.json` (never run manual multi-turn Drive searches or read 10+ raw PNGs in the parent coordinator).
- If `tos_exists` is `false`, transcribe `tos_candidates` into `<run_dir>\tos.json` (using `extract_sources.py render-pages` + `read_file` only if the TOS is a scanned image).
- If `scanned_review_pages` is non-empty, delegate ONLY those specific page numbers to `Model: "flash"` / `"flash_lite"` proofreader subagents.

### 4. Optional NotebookLM Supplementary Pass (**SKIP BY DEFAULT**)
**Skip NotebookLM by default** to save ~200 browser turns and ~40 min. Only invoke the `browser` subagent (`Model: "flash"`) following [notebooklm_protocol.md](./references/notebooklm_protocol.md) if Drive sources have a clear coverage gap for a TOS topic OR Vince explicitly requests NotebookLM.

### 5. Author Per-Topic Readable Trans HTML Fragments (`topics/*.html`)
Fan out **1 `Model: "flash"` worker per TOS row** in `tos.json` (via `run_exam_prep_workflow.py` or `invoke_subagent`), each reading ONLY its single pre-sliced `<run_dir>\topic_packets\<id>_<slug>.txt` in 1 `read_file` call and writing exclusively to `<run_dir>\topics\<order:02d>_<slug>.html` using Controlled Medical English and the unified LCUP Med Studio markup (never calling `run_command` or manual fit checks):
- **Default Readable Trans Layout (`"layout_mode": "trans"`):** Lift the strict 1-page cap so each brief flows naturally across **1.5–3 A4 pages** at standard LCUP Trans typography (`8.0pt` Inter, `1.30` line-height, `Source Serif 4` doc-title, solid `h2` nav bars without ellipsis clipping, rich semantic callout boxes, subject-tinted hairline tables), keeping **100% of exam-tested facts, statutory cutoffs, mechanisms, and lecturer caveats**. (Use `"layout_mode": "onepage"` only if strict 1-page sheets are explicitly requested.)
- Max 3 heading levels (`<h2>`, `<h3>`, `<h4>`); keep `<h2>` and `<h3>` short (`<= 42` chars) and strictly unnumbered.
- Max 3 bullet levels (`<ul>` disc -> circle -> square). Keep every bullet **<= 2 rendered lines (`<= 105` chars L1 / `96` L2 / `88` L3) via lossless structural splitting — NEVER drop clinical details, qualifiers, or exceptions to shorten a line**; always decompose multi-clause facts or enumerations (`>= 3` items) into nested child bullets going down one level (or promote the outer grouping bullet to `<h4>` if it would exceed 3 levels).
- Semantic callout boxes: `.callout-highyield`, `.callout-clinical`, `.callout-erratum` (only for actual lecturer/source errata), `.callout-summary`.
- Clean `.trans-table` comparison matrices with concise 1–2 line cells (never 4–5 line prose paragraphs inside cells).
- No raw LaTeX (`$...$`, `\frac`), no `[cite: N]` tokens, and no dangerous abbreviations (`U`, `QD`, `QOD`, `OD/OS/OU`, `MS`).
- **Content target:** Aim for **4,500–9,500 visible characters** per TOS topic depending on weight/breadth, prioritizing scannable hierarchy and zero crowding.

### 6. Build Rapid Review PDF (Internal: Trans Packet)
First run the zero-Chrome preflight density & prose check (with `--auto-fix --trans-layout`), then build the single Rapid Review PDF:
```powershell
& $Py "$Proj\build_trans_packet.py" "<run_dir>" --preflight --auto-fix --trans-layout
& $Py "$Proj\build_trans_packet.py" "<run_dir>" --auto-fix --trans-layout
```
- `--trans-layout` (auto-enabled when `tos.json` has `"layout_mode": "trans"`) locks standard LCUP Trans formatting (`tier0` `8.0pt`, `1.30` lh, `FLOW_TRANS`, `tag_compact_tables`/`tag_wide_tables`, `LAYOUT_AUTOFIT_SCRIPT`) and emits **only** `<Subject>_<Exam>_Rapid_Review.pdf` by default (pass `--emit-individual-topics` only if individual PDFs are explicitly requested).
- Omit `--trans-layout` only when strict 1-page-per-topic progressive tiering (`8.0pt -> 7.6pt -> 7.2pt -> 6.8pt`) is explicitly requested.
- Note on naming: `trans packet` and `samplex` are internal terms only; user-facing deliverables are titled **Rapid Review** and **Question Bank**.
- Check `<run_dir>\output\trans_build_report.json` and confirm `status == "PASS"`, `errors == []`, and `packet_parity_ok == true`.

### 7. Compile Question Bank PDF (Internal: Samplex, `samplex_data.json` + `build_samplex.py`)
1. Extract eligible LCUP past-exam occurrences into `<run_dir>\batches\skeleton_items.json` deterministically using `extract_sources.py parse-mcqs` (and visually inspect/fix any `NEEDS_REVIEW` or `VISUAL_FIGURE_REFERENCED` items). Pre-score suggested topics and deduplicate exact + safely permuted-choice verbatim twins **before** LLM annotation via `samplex_prep.py` (near-repeats with altered stems or wording stay in the batches with `near_repeat_hint_from` so polarity/`NOT`/`EXCEPT` changes are always verified):
   ```powershell
   & $Py "$Proj\samplex_prep.py" split --skeleton "<run_dir>\batches\skeleton_items.json" --tos "<run_dir>\tos.json" --out-dir "<run_dir>\batches" --batch-size 25
   ```
2. Fan out **parallel `Model: "flash"` workers** (one per `raw_batch_XX.json`, ~25 canonical topic-grouped items each) reading ONLY `raw_batch_XX.json` + the 1–2 relevant `topics/*.html` files listed in `batch_manifest.json` to emit **compact patch JSON** into `<run_dir>\batches\annotated_batch_XX.json` (see [schemas_and_examples.md](./references/schemas_and_examples.md) Section 4). Cap external lookups at `<= 1` parallel `search_web` wave (`<= 4` queries) and never call `run_command`. Escalate `UNRESOLVED`, `NEEDS_REVIEW`, or statutory/guideline-conflicted items to `Model: "inherit"`.
3. Merge compact patches, reconstruct verbatim stems/choices, remap keys onto ordered & shuffled-choice twins, sanitize prose, compute both `VERBATIM` and `CONCEPT` `repetition_ledger` groups, and emit `samplex_data.json` directly:
   ```powershell
   & $Py "$Proj\samplex_prep.py" merge "<run_dir>" --tos "<run_dir>\tos.json" --inventory "<run_dir>\sources_inventory.json"
   & $Py "$Proj\build_samplex.py" "<run_dir>"
   ```
4. Check `<run_dir>\output\samplex_build_report.json` and confirm `status == "PASS"` and zero errors.

### 8. Visual Verification, 2-File Drive Upload, and Cleanup
1. Spot-check `2–3` representative pages (cover, first item/topic page, last page) at `--dpi 100 --format jpg` using `extract_sources.py render-pages` + `read_file` (never `read_file` full binary PDFs in the coordinator) to verify clickable TOC links, exact page numbers, single-line headings, subject color palette, `<br>`-separated MCQ choices, and `PAGE X OF Y` footers.
2. Upload ONLY the 2 verified PDFs (`<Subject>_<Exam>_Rapid_Review.pdf` and `<Subject>_<Exam>_Question_Bank.pdf`) to `VT/01_Med_YL3/<Subject>/04_Exams/<ExamTag>/` under `tan.vincentchristian@gmail.com` in parallel:
   ```powershell
   & $Py "$Proj\upload_deliverables.py" --run-dir "<run_dir>" --subject "<Subject>" --exam "<ExamPeriod>"
   ```
3. Clean temporary downloads/PNGs via `state.py cleanup --run-dir "<run_dir>"` and report exact file links, Drive links, audit status badges, and any flagged overflows or unresolved items.

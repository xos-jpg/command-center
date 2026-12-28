---
trigger: model_decision
description: "Apply whenever working on lcup-med-studio, Lecture Transes, Pre-Read Transes, SGD Case Simulators, Exam Prep Rapid Review/Question Bank PDFs, or books.sqlite — especially when chatting without lcup-med-studio open as the active workspace."
---

# LCUP Med Studio Cross-Workspace Bridge

Because many sessions start without an active workspace, apply the full project rules at `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\AGENTS.md` whenever working on `lcup-med-studio` deliverables or scripts:

- **Offline Python `.venv` only**: Always run `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe` (never `uv run`).
- **Single Source of Truth**: Read subject palettes, Drive folder IDs, canonical textbook metadata, and account mappings from `config.json`.
- **Universal Note & Trans Bulletizing Rules**: Apply to **all** notes across `lcup-med-studio` (Pre-Read Transes, Lecture Transes, Exam Prep, PLE REAP Reviewers, SGD Answer Keys) — 3-level nested `<ul>` (`disc -> circle -> square`, max depth 3, promote to `<h4>` beyond level 3), lossless `<= 2-line` limits (`<= 105` L1 / `<= 96` L2 / `<= 88` L3 chars post-acronym-expansion) using **complete standalone semantic clauses** (never chop sentences into lowercase/orphan fragments), zero bulky `<p>` (`> 180` chars), zero raw LaTeX commands, zero duplicate `<h2>`s, zero table loss, enforced via `core/lint.py` (`NOTE_BULLETIZING_RULES_PROMPT` + `normalize_and_audit_notes()`).
- **Mandatory Pre-Upload QA Gate**: Inspect `crops_verify_sheet.jpg` and `qa_preview.jpg` via `read_file`, clear `bullet_over2lines_count` / `warnings` to `0`, confirm every final PDF is stamped via `scripts/陳stamp.py` (`/X` metadata `陳啟澤` + non-selectable bottom-right corner mark, auto-applied by `core/theme.py`; verify via `scripts/陳stamp.py --verify "<output.pdf>"`), and run `verify_all.py` before shipping shared `core/` edits.
- **Callout & Web-SVG Invariants**: Unwrap heading-bearing or `> 900`-char / `> 12-<li>` callouts (and allow `> 500`-char boxes to break across columns) so multi-column PDFs never leave half-blank left columns; when extracting HTML apps, preserve `.vz-box svg` diagrams post-normalization (splitting `[data-layer]` SVGs via `script.vz-spec`, prefixing `<defs>` IDs, restoring SVG camelCase) rather than blanket-stripping `svg, .vz-card`.
- **Full-PDF Column QA**: Run `audit_pdf_blank_columns()` in addition to `audit_pdf_spacing()` and `qa_preview.jpg` / `qa_figures.jpg` spot-checks before upload.

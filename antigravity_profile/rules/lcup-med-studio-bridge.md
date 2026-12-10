---
trigger: model_decision
description: "Apply whenever working on lcup-med-studio, Lecture Transes, Pre-Read Transes, SGD Case Simulators, Exam Prep Rapid Review/Question Bank PDFs, or books.sqlite — especially when chatting without lcup-med-studio open as the active workspace."
---

# LCUP Med Studio Cross-Workspace Bridge

Because many sessions start without an active workspace, apply the full project rules at `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\AGENTS.md` whenever working on `lcup-med-studio` deliverables or scripts:

- **Offline Python `.venv` only**: Always run `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe` (never `uv run`).
- **Single Source of Truth**: Read subject palettes, Drive folder IDs, canonical textbook metadata, and account mappings from `config.json`.
- **Mandatory Pre-Upload QA Gate**: Inspect `crops_verify_sheet.jpg` and `qa_preview.jpg` via `read_file`, clear `bullet_over2lines_count` / `warnings` to `0`, and run `verify_all.py` before shipping shared `core/` edits.

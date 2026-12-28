---
trigger: model_decision
description: "Apply whenever reading, searching, uploading, or modifying Gmail, Google Drive, Google Calendar, Docs, Sheets, or Slides across Vince's LCUP and Personal Google accounts."
---

# Google Workspace Routing & Account Rules

## 1. Account Defaults & Switching (`AGY_ACCOUNT`)
Never assume both Gmail and Drive share the same default account:

| Plugin / CLI | Default Account | Secondary Account (Switch via `AGY_ACCOUNT=...`) |
| :--- | :--- | :--- |
| `gmail` | `vincentchristian.tan@email.lcup.edu.ph` (**LCUP**) | `tan.vincentchristian@gmail.com` (**Personal**) |
| `gdrive` | `tan.vincentchristian@gmail.com` (**Personal**) | `vincentchristian.tan@email.lcup.edu.ph` (**LCUP**) |
| `gcalendar`, `gdocs`, `gsheets`, `gslides` | `tan.vincentchristian@gmail.com` (**Personal**) | *(none connected)* |

- In **PowerShell**, set `$env:AGY_ACCOUNT = "<account>"` before running the command (never use POSIX `AGY_ACCOUNT=... cmd` inline syntax).
- Always use namespaced subcommands (`readonly ls`, `readonly search`, `readonly download`, `readonly export`, `mutate upload`, `mutate update`, `mutate mkdir`) — never deprecated flat commands.

## 2. Fresh-Shell CLI Wrapper Registration
In a fresh PowerShell session where `gmail`, `gcalendar`, or `gdrive` is not yet on `PATH`, verify/register the plugin wrapper scripts first:
- `C:\Users\vince\.gemini\config\plugins\gmail\skills\gmail\scripts\gmail.cmd`
- `C:\Users\vince\.gemini\config\plugins\gcalendar\skills\gcalendar\scripts\gcalendar.cmd`
- `C:\Users\vince\.gemini\config\plugins\gdrive\skills\gdrive\scripts\gdrive.cmd`
- **After running `--version` once, ALWAYS invoke the bare command (`gdrive`, `gmail`, `gcalendar`)** — never call the `.cmd` script path for real queries, or Antigravity OAuth credentials will not resolve.

## 3. Drive Hierarchy & Single Source of Truth
- **Personal deliverables root**: `VT/01_Med_YL3/<Subject>/` with subfolders `01_Pre-Read Transes`, `02_Lecture Transes`, `03_SGD Simulator`, and `04_Exams`.
- **Personal general references root**: `VT/00_References/` (`vt_references_folder_id` — sits directly under `VT/`, outside `01_Med_YL3/`, holding TOS, Compiled Batch Transes, Calendars, Prof slides, `PLE_REAP_Condensed_Clinical`, and `PLE_REAP_Full_Markdown`).
- **LCUP school account**: Holds Batch 2028 transes, PPTs, medical textbooks, schedules, and old exams/quizzes.
- **Never hardcode volatile Drive folder IDs**: Read live folder IDs, subject mappings, calendar patterns, and professor allowlists/denylists directly from `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\config.json`.

## 4. High-Autonomy Safety Boundaries
- **Proceed automatically** (when requested by Vince): read-only queries across both accounts, Drive uploads/updates for deliverables or snapshots, and Google Calendar event edits/creations.
- **Require explicit confirmation before**:
  1. Sending, replying to, or forwarding any Gmail message (creating drafts is safe; sending is gated).
  2. Permanently deleting/trashing Drive files or changing Drive sharing/permissions.

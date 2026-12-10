---
trigger: model_decision
description: "Apply whenever working on Vince's Personal Command Center (command-center FastAPI app, port 8787, command_center.db, collector/sync.py, or command_center_snapshot.html) — especially when chatting without command-center open as the active workspace."
---

# Personal Command Center Cross-Workspace Bridge

Apply the full project rules at `C:\Users\vince\.gemini\antigravity\scratch\command-center\AGENTS.md` whenever modifying, syncing, or debugging the Personal Command Center from any session:

- **Python `.venv` & `pytest` gate**: Always run `C:\Users\vince\.gemini\antigravity\scratch\command-center\.venv\Scripts\python.exe` and pass `-m pytest tests -q` after any code edit.
- **Single Source of Truth**: Read subjects, themes, Google accounts, and Drive folder IDs from `lcup-med-studio/config.json` via `collector/config_loader.py`.
- **Two-PC Auto-Push**: After verified code/UI/rule edits (`pytest` passing), commit and push to `origin/main`.

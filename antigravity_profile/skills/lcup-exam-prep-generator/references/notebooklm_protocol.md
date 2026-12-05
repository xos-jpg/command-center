# NotebookLM Supplementary Sourcing Protocol

Use this protocol when the user wants to include notes or sources from their **NotebookLM** notebooks (specifically **"REAP Reviewers"** and **"3rd Year Notebook"**) alongside Google Drive sources.

> [!NOTE]
> Consumer Google NotebookLM (`https://notebooklm.google.com/`) has no public API or CLI connector. Access it interactively via Antigravity's `browser` subagent (`Model: "flash"`).

## Step-by-Step Browser Subagent Workflow

1. **Invoke `browser` subagent (`Model: "flash"`):**
   Instruct the browser subagent to:
   - Navigate to `https://notebooklm.google.com/`
   - Check if the user is signed in. If a Google login / 2FA screen appears, **pause immediately** and report `LOGIN_REQUIRED` without guessing or looping. (Ask the user to sign in inside the browser pane, then resume via `send_message` to the same subagent conversationId.)
   - Once signed in, locate the user's notebooks matching **"REAP Reviewers"** and **"3rd Year Notebook"** (or exact matching titles visible on the dashboard).

2. **Inventory Notebook Sources Before Querying:**
   - Open each target notebook (`REAP Reviewers`, `3rd Year Notebook`).
   - List the titles of sources loaded inside each notebook and compare them against `<run_dir>/source_manifest.json`.
   - Identify any notebook sources **not** already captured in Google Drive (e.g., personal study notes, pasted lecture summaries, extra PDFs, or audio overviews).

3. **Targeted TOS Queries Inside NotebookLM:**
   - For the active `<Subject>` and `<ExamTag>`, query the notebook in focused batches matching the TOS topics in `<run_dir>/tos.json` — asking specifically for:
     * Definitions, classifications, diagnostic cutoffs, and drug regimens emphasized in those sources
     * Exact source citations / document names returned by NotebookLM's grounded answers
     * Any lecturer emphasis notes or high-yield clinical pearls missing from Drive transes
   - Read any saved NotebookLM "Studio" notes visible in the right/notes pane that match the target subject/exam.

4. **Record Attributed Findings (`<run_dir>/notebooklm_notes.json`):**
   Store extracted findings structured by TOS topic ID with explicit attribution:
   ```json
   {
     "notebook_titles_checked": ["REAP Reviewers", "3rd Year Notebook"],
     "extra_sources_not_in_drive": ["..."],
     "topic_notes": [
       {
         "tos_topic_id": "T01",
         "notebook": "REAP Reviewers",
         "cited_sources": ["REAP_Pedia.pdf", "User Note: Cardiology High-Yield"],
         "findings": ["..."],
         "conflicts_with_lecture": []
       }
     ]
   }
   ```
   - Never treat NotebookLM answers as infallible if they lack a visible source citation; cross-verify critical drug doses and numerical cutoffs against the underlying Drive PDFs or authoritative clinical guidelines before embedding them into `topics/*.html` or `samplex_data.json`.

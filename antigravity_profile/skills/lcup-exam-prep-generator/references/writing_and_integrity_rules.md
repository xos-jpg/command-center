# Writing, Clinical Integrity, and Audit Rules

## 1. Priority Order
Resolve any tension using this strict hierarchy:
- **P0 — Accuracy, source integrity, clinical safety, honesty:** zero fabrication; verbatim question fidelity; honest disclosure of unreadable, missing, or unresolved sources.
- **P1 — Scope & completeness:** account for every TOS row and every eligible readable LCUP past-exam occurrence without artificial caps or silent omissions.
- **P2 — Deliverable architecture:** Strictly **2 deliverables per subject**: (1) a compiled **Rapid Review** PDF (cover with clickable TOS TOC, high-yield cramming study guide, generalized source inventory grounding, and 1-page sheet per TOS topic), and (2) a separate **Question Bank** compilation PDF with Cross-Year Repetition Ledger. (`trans packet` and `samplex` are internal terms only — never use them in user-facing deliverable titles or headers.)
- **P3 — Educational quality:** complete mechanisms, discriminating features, diagnostic criteria, verified drug regimens/doses, and per-choice distractor rationales.
- **P4 — Language & visual format:** Controlled Medical English in all newly written text; 100% visual parity with `lcup-obs-trans-automation`.
- **P5 — Packaging & presentation:** verified local PDFs and Drive upload links.

## 2. Controlled Medical English (ASD-STE100 Style)
Apply these rules to **all newly written** trans bullets, callouts, table cells, rationales, and reference anchors (NEVER rewrite verbatim past-exam stems or choices):
1. **One concept, one term:** Use standardized SNOMED CT / MeSH clinical names consistently. Do not rotate synonyms for stylistic variety; clarify lecturer-specific phrasing parenthetically if helpful.
2. **Short, single-concept clauses:** Aim for `<= 20–25` words per sentence/bullet item. Eliminate filler prose.
3. **Unambiguous modifier placement:** Keep age group, timing, laterality, severity, and population immediately beside the entity they modify.
4. **Explicit causality and qualifiers:** Use direct verbs (*causes*, *inhibits*, *increases*, *decreases*, *indicates*, *contraindicates*, *distinguishes*) and explicit uncertainty qualifiers (*suspected*, *probable*, *consistent with*).
5. **Active voice:** Explain distractors directly (e.g., `"Option A describes acute pyelonephritis, which presents with costovertebral angle tenderness and fever."`).
6. **Ban dangerous shorthand in newly written prose:**
   - Write `units`, never `U` (e.g., `10 units`, not `10 U`).
   - Write `once daily`, never `QD`; write `every other day`, never `QOD`.
   - Write `morphine sulfate` or `magnesium sulfate`, never `MS`.
   - Write `right eye`, `left eye`, or `both eyes`, never `OD`, `OS`, or `OU`.
7. **Zero raw LaTeX & zero citation tokens:** Never emit `$...$`, `\frac`, `\alpha`, or `[cite: N]`. Format math in clean Unicode (`<=`, `>=`, `±`, `×`, `÷`, `→`) or HTML (`<sup>`, `<sub>`), and cite readable anchors (`REAP Pedia p. 14`, `Nelson Ch. 188`, `LCUP Ped2 LE3 2024 #14`).
8. **Break down multi-item enumerations into nested child bullets:** Never cram multi-item enumerations (`>=3` items such as diagnostic criteria, risk factors, clinical signs/symptoms, causes, complications, indications, subtypes, or drug options) into a single comma-separated prose sentence inside a bullet. Turn the lead-in label into the parent bullet and break each enumerated item onto its own nested child bullet one level down (e.g., `<li><strong>Fruits:</strong><ul><li>Banana</li><li>Apple</li><li>Mango</li></ul></li>`). Simple 2-item pairs may stay inline when natural. If nesting an enumeration would exceed the 3-level bullet cap (`disc -> circle -> square`), promote the outer grouping bullet to an `<h4>` subheading.

## 3. Source Attribution & Conflict Rules
Maintain explicit distinctions between:
- **LCUP lecture transes / PPTs / recordings** (what LCUP faculty taught and emphasized for grading)
- **REAP Reviewers** (`REAP_*.pdf` high-yield board review points)
- **NotebookLM notebooks** (`REAP Reviewers`, `3rd Year Notebook`)
- **LCUP past exams / quizzes** (verbatim tested stems, choices, and historical keys)
- **External current clinical guidelines** (e.g., Nelson, Harrison, Williams, IDSA, KDIGO, AHA/ACC)

If a lecturer's stated cutoff or regimen conflicts with current guidelines, **preserve both** with explicit attribution inside a callout (e.g., lecturer rule for LCUP exam vs. current guideline recommendation).

## 4. Samplex Compilation & Key Integrity
- **School priority:** Focus on **LCUP** past examinations (`PRIMARY_LCUP`). Keep non-LCUP external papers (`SECONDARY_EXTERNAL`) excluded unless the user asks to include them; if ever included, label every item `[EXTERNAL]`.
- **No artificial caps:** Compile **all** eligible readable occurrences matching the TOS scope across available LCUP academic years. Never deduplicate occurrences across separate exams — track them in `repetition_ledger` (`VERBATIM` vs `CONCEPT`) and tag each occurrence.
- **Verbatim MCQs & formatting:** Preserve original stem wording and exact choice labels/order. Choices render as plain text separated by `<br>` (strictly zero `<ul>` or `<li>`).
- **Answer-key integrity:**
  - `LECTURER_KEY`: Answer key explicitly provided by LCUP source/key.
  - `INDEPENDENTLY_RESOLVED`: Key missing from source, but defensibly proven from lecture/REAP/authoritative text.
  - `UNRESOLVED`: Evidence is missing, ambiguous, or contradictory — never guess just to populate a green key line! Record `UNRESOLVED` internally in `samplex_data.json`; `build_samplex.py` excludes unresolvable items from the rendered Question Bank PDF and omits provenance/highlight-conflict markers from user-facing output (store highlight discrepancies in `internal_audit_note`).
- **Per-choice rationales:** Every resolved question must explain why the key is right AND explicitly address **every single distractor** (`A`, `B`, `C`, `D`, etc.).

## 5. Rapid Review Layout & Worker Efficiency Policy
- **Default Readable Trans Layout (`--trans-layout` / `layout_mode="trans"`):** Flow each TOS topic naturally across 1.5–3 A4 pages using standard LCUP Trans typography (`8.0pt` Inter, `1.30` line-height, `0.44in/0.42in/0.50in/0.42in` margins, `16pt` column gap). Keep 100% of exam-tested facts, statutory cutoffs, and caveats; keep leaf bullets `<= 18–20` words, break `>= 3`-item enumerations into nested child bullets, and keep `.trans-table` cells to 1–2 lines.
- **Opt-In 1-Page Mode (`onepage`):** Only when strict 1-page sheets are explicitly requested, omit `--trans-layout` so `build_trans_packet.py` steps through `8.0pt -> 7.6pt -> 7.2pt -> 6.8pt`. Never clip, truncate, or shrink below `6.8pt`; if a topic genuinely overflows `6.8pt`, leave it `OVERFLOW_FLAGGED` and disclose it.
- **Worker efficiency:** Trans authoring and Samplex annotation workers must NOT run `run_command` validation/fit loops; `build_trans_packet.py --auto-fix` and `samplex_prep.py merge --sanitize` handle prose linting, density scaling, and JSON validation deterministically. Cap Samplex external `search_web` verification at `<= 1` parallel wave (`<= 4` queries per batch), and cap workflow batch concurrency at `max_concurrent=6` to avoid Flash HTTP 429 bursts. Use `flash_lite` for born-digital parse triage/pre-flight, `flash` for scanned OCR/authoring/annotation, and `inherit` only for escalation.

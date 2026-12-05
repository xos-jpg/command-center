# Input Schemas and HTML Fragment Rules

## 1. `tos.json` Schema (`<run_dir>/tos.json`)

```json
{
  "institution": "LA CONSOLACION UNIVERSITY PHILIPPINES • COLLEGE OF MEDICINE",
  "subject": "Pediatrics II",
  "exam_period": "Long Exam 3",
  "exam_tag": "LE3",
  "academic_year": "AY 2026–2027",
  "tos_source": "LCUP Year III Pediatrics II LE3 TOS",
  "topics": [
    {
      "id": "T01",
      "order": 1,
      "title": "Kawasaki Disease",
      "subtitle": "Including Pediatric Vasculitis and Coronary Monitoring",
      "items": 10,
      "weight_pct": 12.5,
      "lecturer": "Dr. Santos",
      "sources": ["LCUP YL3 Ped2 Trans", "REAP Pedia p. 42"],
      "subtopics": ["Diagnostic criteria", "IVIG and Aspirin", "Coronary aneurysm"],
      "keywords": ["Kawasaki", "mucocutaneous", "IVIG", "aspirin", "coronary"],
      "html_file": "01_kawasaki_disease.html"
    }
  ]
}
```

## 2. Per-Topic HTML Fragment Rules (`<run_dir>/topics/*.html`)

Each file is a **body fragment only** (no `<html>`, `<head>`, or `<body>` tags):
- **Typography & Titles:** Uses the 2-font Adobe Source Superfamily system (`Source Serif 4` for Title Case `title` + ALL-CAPS `<h3>` H2 + TOC `CONTENTS`/Roman numerals/H1; `Source Sans 3` for compact uppercase `subtitle`, ALL-CAPS `<h2>` H1 banners, left-barred Title Case Bold `<h4>` H3, TOC H2, table headers, and body prose). Spell out `and` instead of `&` in titles/headings where natural, and keep `title` short (put any secondary concept in optional `subtitle`).
- **Headings:** Max 3 levels (`<h2>`, `<h3>`, `<h4>`). Keep `<h2>` and `<h3>` short (`<= 42` chars) and **unnumbered** — `build_trans_packet.py` handles typography and single-line sizing automatically.
- **Bullets:** Max 3 levels (`<ul>` disc -> circle -> square). Keep bullets concise and scannable.
- **Tables:** `<table class="trans-table"><thead><tr><th>...</th></tr></thead><tbody>...</tbody></table>`
- **Callouts:**
  - `<div class="callout-highyield"><strong>HIGH-YIELD:</strong> ...</div>`
  - `<div class="callout-clinical"><strong>CLINICAL PEARL:</strong> ...</div>`
  - `<div class="callout-summary"><strong>FRAMEWORK:</strong> ...</div>` (**never** mention the lecturer's name, credentials, or institution inside `.callout-summary` / overview boxes)
  - `<div class="callout-erratum"><strong>ERRATUM:</strong> ...</div>`
- **Figures:** `<figure class="figure-card"><img src="rendered_pages/example.png" alt="..." /><figcaption><strong>Figure:</strong> ...</figcaption></figure>` (relative paths to `<run_dir>` resolve automatically).

## 3. `samplex_data.json` Schema (`<run_dir>/samplex_data.json`)

```json
{
  "institution": "LA CONSOLACION UNIVERSITY PHILIPPINES • COLLEGE OF MEDICINE",
  "year_level": "3",
  "subject": "Pediatrics II",
  "exam_period": "Long Exam 3",
  "exam_tag": "LE3",
  "academic_years_compiled": ["Batch 2026", "Batch 2027", "Batch 2028"],
  "tos_source": "LCUP Pediatrics II LE3 TOS",
  "school_focus": "LCUP",
  "sources_inventory": [
    {
      "source_id": "LCUP-B27-PED-LE3",
      "filename": "LCUP_Ped2.pdf (LE3 Section)",
      "school": "LCUP",
      "school_tier": "PRIMARY_LCUP",
      "academic_year": "2025-2026 (Batch 2027)",
      "exam_name": "Pediatrics II Long Exam 3",
      "total_items_in_source": 50,
      "eligible_readable": 48,
      "out_of_scope": 2,
      "unreadable_incomplete": 0,
      "notes": "2 items excluded as out-of-scope (LE2 hematology)."
    }
  ],
  "repetition_ledger": [
    {
      "group_id": "REP-01",
      "repeat_type": "VERBATIM",
      "concept": "First-line IVIG dosing and timing in acute Kawasaki disease",
      "tos_topic_id": "T01",
      "tos_topic_title": "Kawasaki Disease & Pediatric Vasculitis",
      "occurrences": [
        {
          "occurrence_id": "LCUP-B27-LE3-Q004",
          "source_label": "LCUP Batch 2027 LE3",
          "item_no": "4"
        },
        {
          "occurrence_id": "LCUP-B26-LE3-Q011",
          "source_label": "LCUP Batch 2026 LE3",
          "item_no": "11"
        }
      ]
    }
  ],
  "items": [
    {
      "occurrence_id": "LCUP-B27-LE3-Q004",
      "tos_topic_id": "T01",
      "tos_topic_title": "Kawasaki Disease & Pediatric Vasculitis",
      "source_id": "LCUP-B27-PED-LE3",
      "source_label": "LCUP Batch 2027 LE3",
      "school_tier": "PRIMARY_LCUP",
      "academic_year": "2025-2026",
      "item_no": "4",
      "repeat_group_id": "REP-01",
      "repeat_type": "VERBATIM",
      "repeat_sources_label": "LCUP Batch 2027 LE3 #4; LCUP Batch 2026 LE3 #11",
      "stem": "Verbatim stem text exactly as printed in the source exam.",
      "choices": [
        {"label": "A", "text": "Choice A verbatim text"},
        {"label": "B", "text": "Choice B verbatim text"},
        {"label": "C", "text": "Choice C verbatim text"},
        {"label": "D", "text": "Choice D verbatim text"}
      ],
      "key_letter": "B",
      "key_concept": "IVIG 2 g/kg single infusion plus aspirin within 10 days of fever onset",
      "key_status": "LECTURER_KEY",
      "correct_rationale": "Controlled Medical English explanation of why B is correct.",
      "distractor_rationales": {
        "A": "Why Choice A is incorrect and when it would apply.",
        "C": "Why Choice C is incorrect and when it would apply.",
        "D": "Why Choice D is incorrect and when it would apply."
      },
      "reference_anchor": "LCUP Pediatrics II LE3 2025 #4; Nelson Textbook of Pediatrics Ch. 190",
      "incomplete_flag": false,
      "incomplete_note": ""
    }
  ]
}
```
- `key_status` must be one of `LECTURER_KEY`, `INDEPENDENTLY_RESOLVED`, or `UNRESOLVED`.
- When `key_status` is `UNRESOLVED`, `key_letter` may be `null` and `correct_rationale` may be empty, while `key_concept` or `incomplete_note` states what evidence is missing (excluded from rendered Question Bank PDF).
- Optional `internal_audit_note` stores highlight-conflict or source-inconsistency notes for internal QA only (never rendered in the Question Bank PDF).
- `repeat_type` must be `VERBATIM` or `CONCEPT`.

## 4. Compact Samplex Annotation Patch Schema (`batches/annotated_batch_XX.json`)

To avoid wasting output tokens re-echoing verbatim stems and choices, batch workers write **compact patch objects** keyed by `occurrence_id`. `samplex_prep.py merge` automatically merges these onto `raw_batch_XX.json` / `skeleton_items.json` and strips helper fields:

```json
[
  {
    "occurrence_id": "LCUP-B27-PED-LE3-Q004",
    "tos_topic_id": "T01",
    "tos_topic_title": "Kawasaki Disease & Pediatric Vasculitis",
    "key_letter": "B",
    "key_status": "LECTURER_KEY",
    "key_concept": "IVIG 2 g/kg single infusion plus aspirin within 10 days of fever onset",
    "correct_rationale": "Single-dose IVIG 2 g/kg given with aspirin within 10 days lowers coronary aneurysm incidence from ~25% to <5%.",
    "distractor_rationales": {
      "A": "Amoxicillin treats bacterial infections, not sterile Kawasaki vasculitis.",
      "C": "Corticosteroid monotherapy without IVIG is inferior for aneurysm prevention.",
      "D": "Empiric vancomycin plus ceftriaxone treats bacterial sepsis or meningitis."
    },
    "reference_anchor": "LCUP Batch 2027 LE3 #4; 01_kawasaki_disease.html"
  },
  {
    "occurrence_id": "LCUP-B27-PED-LE3-Q099",
    "out_of_scope": true
  }
]
```
- Optional typo-fix overrides (only when fixing an OCR error): `stem_override`, `choices_override`, `reviewed_confirmed`.

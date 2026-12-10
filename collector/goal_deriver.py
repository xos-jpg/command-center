"""Deterministic rule-based goal & itemized task derivation from DB items."""
from __future__ import annotations

from typing import Any

from server.db import Database

_EXAM_KEYWORDS = ("exam", "le1", "le2", "le3", "le4", "quiz", "osce", "practical", "finals", "midterm")
_SGD_KEYWORDS = ("sgd", "case", "pbl", "small group")
_LAB_KEYWORDS = ("lab", "histopath", "microscopy", "worksheet")
_TRANS_KEYWORDS = ("trans", "lecture", "pre-read", "preread", "chapter", "topic")

STUDY_PLAYBOOKS: list[dict[str, str]] = [
    {
        "id": "exam_70_30",
        "label": "Exam Prep (70/30 QBank + Rapid Review)",
        "hint": "70% QBank (hide keys, commit, distractor autopsy) + 30% Rapid Review cover-recall. Red-mark misses only (<=10%).",
    },
    {
        "id": "night_before",
        "label": "Night-Before Blitz (3–4h Triage)",
        "hint": "Repetition Ledger + latest Batch QBank first -> targeted Rapid Review callouts/tables -> re-test misses to 100%.",
    },
    {
        "id": "lecture_trans",
        "label": "Lecture Trans (Active Single-Pass)",
        "hint": "15m Pre-Read skim (no highlighting) -> 1 active cover-recall pass + margin questions -> 20m weekend re-test.",
    },
    {
        "id": "sgd_case",
        "label": "SGD Case (Spoiler-Free Generation)",
        "hint": "Attempt guide questions & differentials spoiler-free before peeking -> check rationales & CPG anchors.",
    },
    {
        "id": "none",
        "label": "Blank Goal (No Template)",
        "hint": "Creates an empty goal so you can add custom itemized tasks manually.",
    },
]


def build_playbook_tasks(playbook: str, title: str, subject_tag: str = "General") -> list[str]:
    """Expand an LCUP Med Studio evidence-based study playbook into itemized goal tasks."""
    key = (playbook or "none").strip().lower()
    subj = (subject_tag or "General").strip() or "General"
    clean_title = (title or subj).strip() or subj

    if key == "auto":
        lower = clean_title.lower()
        if any(k in lower for k in _EXAM_KEYWORDS):
            key = "exam_70_30"
        elif any(k in lower for k in _SGD_KEYWORDS):
            key = "sgd_case"
        elif any(k in lower for k in _TRANS_KEYWORDS):
            key = "lecture_trans"
        else:
            key = "none"

    if key == "exam_70_30":
        return [
            f"Check {subj} TOS weights & drill QBank Repetition Ledger (VERBATIM/CONCEPT repeats)",
            f"QBank Block Pass (70%): Hide keys, commit to letter, mark ? guesses ({clean_title})",
            f"Distractor Autopsy: Log miss/? traps & red-mark ONLY gaps in {subj} Rapid Review (<=10%)",
            f"Rapid Review Cover-Recall (30%): Quiz summary tables & Exam Trap callouts",
            f"Final Pass: Re-do missed/? QBank items to 100% & skim red-marked lines",
        ]
    if key == "night_before":
        return [
            f"Hr 1–2.5 QBank Blitz: Repetition Ledger + latest Batch exam + top {subj} TOS topics (Commit -> Autopsy)",
            f"Hr 2.5–3.5 Targeted Rapid Review: Red-marked gaps, Exam Trap boxes & cutoff tables only",
            f"Final 30m: Re-test every missed/? item for {clean_title} to 100%, then sleep",
        ]
    if key == "lecture_trans":
        return [
            f"Pre-class (15m): Skim {subj} Pre-Read headings, concept map & tables (no highlighting)",
            f"Post-class: 1 active Lecture Trans pass — cover table columns & write 3–5 margin quiz prompts",
            f"Weekend spacing (20m): Re-test margin prompts for {clean_title} without peeking",
        ]
    if key == "sgd_case":
        return [
            f"Pre-read {subj} case stem & attempt SGD guide questions spoiler-free first",
            f"Draft pathophysiology-grounded differentials for {clean_title} before peeking",
            "Check simulator rationales & log missed clinical/CPG anchors",
        ]
    return []


def _itemize_for_deadline(title: str, kind: str, subject_tag: str) -> list[str]:
    lower = f"{title} {kind}".lower()
    if any(k in lower for k in _EXAM_KEYWORDS) or kind == "exam":
        return build_playbook_tasks("exam_70_30", title, subject_tag)
    if any(k in lower for k in _SGD_KEYWORDS):
        return build_playbook_tasks("sgd_case", title, subject_tag)
    if any(k in lower for k in _LAB_KEYWORDS):
        return [
            f"Review {subject_tag} lab manual / objectives",
            "Prepare required specimens/notes",
            f"Complete {title} submission",
        ]
    return [
        f"Review requirements for {title}",
        f"Draft / prepare {subject_tag} deliverable",
        f"Finalize & submit {title}",
    ]


def _itemize_for_email(subject: str, subject_tag: str, category: str) -> list[str]:
    lower = f"{subject} {category}".lower()
    if any(k in lower for k in _EXAM_KEYWORDS):
        return [
            "Read exam announcement & coverage details",
            f"Check {subject_tag} TOS / schedule",
            "Add study blocks & review materials",
        ]
    if "classroom" in lower or "assignment" in lower or "submission" in lower:
        return [
            "Open Classroom / email instructions",
            f"Complete {subject_tag} task",
            "Verify submission & mark done",
        ]
    return [
        f"Read email: {subject[:60]}",
        "Identify required action or reply",
        "Complete follow-up & mark done",
    ]


def derive_goals_from_db(db: Database) -> dict[str, int]:
    """Derive goals and itemized tasks deterministically from deadlines, events, and emails.

    Returns counts of goals upserted by source_type.
    """
    counts = {"deadline": 0, "exam": 0, "email": 0}
    triage = db.get_triage_map()

    # 1. Custom deadlines
    for dl in db.list_deadlines():
        title = str(dl.get("title") or "").strip()
        if not title:
            continue
        subject_tag = str(dl.get("subject_tag") or "General")
        kind = str(dl.get("kind") or "exam")
        target_iso = str(dl.get("target_iso") or "")
        items = _itemize_for_deadline(title, kind, subject_tag)
        db.upsert_derived_goal(
            source_type="deadline",
            source_id=f"dl:{dl['id']}",
            title=f"Prepare: {title}" if kind == "exam" else title,
            subject_tag=subject_tag,
            target_iso=target_iso,
            itemized_tasks=items,
        )
        counts["deadline"] += 1

    # 2. Upcoming exam/SGD calendar events
    with db.connect() as conn:
        event_rows = conn.execute(
            "SELECT id, title, subject_tag, start_iso FROM calendar_events ORDER BY start_ts ASC LIMIT 60"
        ).fetchall()
    for ev in event_rows:
        ev_id = str(ev["id"])
        tr = triage.get(("event", ev_id), {})
        if tr.get("hidden") or tr.get("irrelevant") or tr.get("done"):
            continue
        title = str(ev["title"] or "").strip()
        if not title:
            continue
        lower = title.lower()
        if not any(k in lower for k in _EXAM_KEYWORDS + _SGD_KEYWORDS):
            continue
        subject_tag = str(ev["subject_tag"] or "General")
        target_iso = str(ev["start_iso"] or "")
        kind = "exam" if any(k in lower for k in _EXAM_KEYWORDS) else "sgd"
        items = _itemize_for_deadline(title, kind, subject_tag)
        db.upsert_derived_goal(
            source_type="exam",
            source_id=f"ev:{ev_id}",
            title=f"Prepare: {title}",
            subject_tag=subject_tag,
            target_iso=target_iso,
            itemized_tasks=items,
        )
        counts["exam"] += 1

    # 3. High-priority / actionable emails
    with db.connect() as conn:
        email_rows = conn.execute(
            """SELECT id, subject, subject_tag, category, priority_score
               FROM emails
               WHERE priority_score >= 60
               ORDER BY priority_score DESC, received_ts DESC
               LIMIT 20"""
        ).fetchall()
    for em in email_rows:
        em_id = str(em["id"])
        tr = triage.get(("email", em_id), {})
        if tr.get("hidden") or tr.get("irrelevant") or tr.get("done"):
            continue
        subj = str(em["subject"] or "").strip()
        if not subj:
            continue
        subject_tag = str(em["subject_tag"] or "General")
        category = str(em["category"] or "")
        items = _itemize_for_email(subj, subject_tag, category)
        db.upsert_derived_goal(
            source_type="email",
            source_id=f"em:{em_id}",
            title=subj,
            subject_tag=subject_tag,
            target_iso="",
            itemized_tasks=items,
        )
        counts["email"] += 1

    return counts

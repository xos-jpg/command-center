"""Deterministic rule-based goal & itemized task derivation from DB items."""
from __future__ import annotations

from typing import Any

from server.db import Database

_EXAM_KEYWORDS = ("exam", "le1", "le2", "le3", "le4", "quiz", "osce", "practical", "finals", "midterm")
_SGD_KEYWORDS = ("sgd", "case", "pbl", "small group")
_LAB_KEYWORDS = ("lab", "histopath", "microscopy", "worksheet")


def _itemize_for_deadline(title: str, kind: str, subject_tag: str) -> list[str]:
    lower = f"{title} {kind}".lower()
    if any(k in lower for k in _EXAM_KEYWORDS) or kind == "exam":
        return [
            f"Review {subject_tag} lecture transes & high-yield notes",
            f"Complete {subject_tag} practice questions / QBank",
            f"Do final rapid review for {title}",
        ]
    if any(k in lower for k in _SGD_KEYWORDS):
        return [
            f"Read {subject_tag} pre-read & case stem",
            "Draft differentials & pathophysiology notes",
            "Review guide questions before SGD",
        ]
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

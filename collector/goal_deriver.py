"""Deterministic rule-based goal & itemized task derivation from DB items."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from server.db import Database

MANILA_TZ = ZoneInfo("Asia/Manila")

DEFAULT_MAX_EMAIL_AGE_DAYS = 7

_EXAM_KEYWORDS = ("exam", "le1", "le2", "le3", "le4", "quiz", "osce", "practical", "finals", "midterm")
_SGD_KEYWORDS = ("sgd", "case", "pbl", "small group")
_LAB_KEYWORDS = ("lab", "histopath", "microscopy", "worksheet")
_TRANS_KEYWORDS = ("trans", "lecture", "pre-read", "preread", "chapter", "topic")

_NON_ACTIONABLE_EMAIL_RE = re.compile(
    r"("
    r"purchase verification|verification code|one[- ]time password|\botp\b|"
    r"order receipt|payment confirmation|security alert|new sign[- ]in|"
    r"upcoming changes to|privacy policy|terms of service|"
    r"grades were recomputed|prefinal grades were emailed|class standing"
    r")",
    re.IGNORECASE,
)

_NON_ACTIONABLE_SENDERS = (
    "googleplay-noreply@google.com",
    "no-reply@accounts.google.com",
    "noreply-accounts@google.com",
    "security@account.meta.com",
)

_MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

_DUE_MONTH_DAY_RE = re.compile(
    r"\b([A-Za-z]{3,9})\s+(\d{1,2})(?:,\s*(\d{4}))?\b"
)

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


def _parse_target_date(target_iso: str) -> date | None:
    raw = (target_iso or "").strip()
    if not raw:
        return None
    try:
        if len(raw) == 10:
            return date.fromisoformat(raw)
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone(MANILA_TZ)
        return dt.date()
    except ValueError:
        try:
            return date.fromisoformat(raw[:10])
        except ValueError:
            return None


def _resolve_due_hint_date(due_hint: str, received_ts: int) -> date | None:
    hint = (due_hint or "").strip()
    if not hint:
        return None
    low = hint.lower()
    rec_date = datetime.fromtimestamp(received_ts, MANILA_TZ).date() if received_ts > 0 else None
    if "yesterday" in low:
        return (rec_date - timedelta(days=1)) if rec_date else date(1970, 1, 1)
    if "today" in low:
        return rec_date
    if "tomorrow" in low:
        return (rec_date + timedelta(days=1)) if rec_date else None
    match = _DUE_MONTH_DAY_RE.search(hint)
    if not match:
        return None
    month = _MONTH_MAP.get(match.group(1).lower())
    if not month:
        return None
    day = int(match.group(2))
    if match.group(3):
        year = int(match.group(3))
    elif rec_date is not None:
        year = rec_date.year
        if rec_date.month >= 11 and month <= 2:
            year += 1
        elif rec_date.month <= 2 and month >= 11:
            year -= 1
    else:
        year = datetime.now(MANILA_TZ).year
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _is_non_actionable_email(subject: str, snippet: str, sender_email: str) -> bool:
    low_sender = (sender_email or "").strip().lower()
    if any(s in low_sender for s in _NON_ACTIONABLE_SENDERS):
        return True
    if _NON_ACTIONABLE_EMAIL_RE.search(f"{subject} {snippet}"):
        return True
    return False


def derive_goals_from_db(
    db: Database,
    *,
    now: datetime | None = None,
    max_email_age_days: int = DEFAULT_MAX_EMAIL_AGE_DAYS,
) -> dict[str, int]:
    """Derive goals and itemized tasks deterministically from upcoming deadlines, events, and recent actionable emails.

    Skips past deadlines, past calendar events, stale/read/non-actionable emails, past-due hints,
    and any derived goal sources previously deleted/dismissed by the user.
    Returns counts of goals upserted by source_type.
    """
    now_dt = now.astimezone(MANILA_TZ) if now is not None else datetime.now(MANILA_TZ)
    now_iso = now_dt.isoformat()
    now_ts = int(now_dt.timestamp())
    today = now_dt.date()
    today_start_ts = int(now_dt.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
    email_cutoff_ts = now_ts - max(1, int(max_email_age_days)) * 86400

    counts = {"deadline": 0, "exam": 0, "email": 0}
    triage = db.get_triage_map()
    dismissed = db.get_dismissed_goal_sources()

    # 1. Upcoming custom deadlines (today or future only)
    for dl in db.list_deadlines():
        title = str(dl.get("title") or "").strip()
        if not title:
            continue
        source_id = f"dl:{dl['id']}"
        if ("deadline", source_id) in dismissed:
            continue
        target_iso = str(dl.get("target_iso") or "")
        target_date = _parse_target_date(target_iso)
        if target_date is not None and target_date < today:
            continue
        subject_tag = str(dl.get("subject_tag") or "General")
        kind = str(dl.get("kind") or "exam")
        items = _itemize_for_deadline(title, kind, subject_tag)
        gid = db.upsert_derived_goal(
            source_type="deadline",
            source_id=source_id,
            title=f"Prepare: {title}" if kind == "exam" else title,
            subject_tag=subject_tag,
            target_iso=target_iso,
            itemized_tasks=items,
        )
        if gid:
            counts["deadline"] += 1

    # 2. Upcoming exam/SGD calendar events (today or future only)
    with db.connect() as conn:
        event_rows = conn.execute(
            """SELECT id, title, subject_tag, start_iso, start_ts
               FROM calendar_events
               WHERE start_ts >= ?
               ORDER BY start_ts ASC
               LIMIT 60""",
            (today_start_ts,),
        ).fetchall()
    for ev in event_rows:
        ev_id = str(ev["id"])
        source_id = f"ev:{ev_id}"
        if ("exam", source_id) in dismissed:
            continue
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
        gid = db.upsert_derived_goal(
            source_type="exam",
            source_id=source_id,
            title=f"Prepare: {title}",
            subject_tag=subject_tag,
            target_iso=target_iso,
            itemized_tasks=items,
        )
        if gid:
            counts["exam"] += 1

    # 3. Recent, unread/pinned, actionable high-priority emails (skip past-due & stale items)
    with db.connect() as conn:
        email_rows = conn.execute(
            """SELECT id, subject, snippet, sender_email, subject_tag, category,
                      priority_score, is_unread, received_ts, due_hint
               FROM emails
               WHERE priority_score >= 60
               ORDER BY priority_score DESC, received_ts DESC
               LIMIT 30"""
        ).fetchall()
    for em in email_rows:
        em_id = str(em["id"])
        source_id = f"em:{em_id}"
        if ("email", source_id) in dismissed:
            continue
        tr = triage.get(("email", em_id), {})
        if tr.get("hidden") or tr.get("irrelevant") or tr.get("done"):
            continue
        snoozed_until = str(tr.get("snoozed_until") or "")
        if snoozed_until and snoozed_until > now_iso:
            continue
        subj = str(em["subject"] or "").strip()
        if not subj:
            continue
        snippet = str(em["snippet"] or "")
        sender_email = str(em["sender_email"] or "")
        if _is_non_actionable_email(subj, snippet, sender_email):
            continue

        received_ts = int(em["received_ts"] or 0)
        due_hint = str(em["due_hint"] or "")
        due_date = _resolve_due_hint_date(due_hint, received_ts)
        if due_date is not None and due_date < today:
            continue

        has_future_due = due_date is not None and due_date >= today
        if received_ts > 0 and received_ts < email_cutoff_ts and not has_future_due:
            continue

        is_unread = bool(em["is_unread"])
        is_pinned = bool(tr.get("pinned"))
        if not is_unread and not is_pinned and not has_future_due:
            continue

        subject_tag = str(em["subject_tag"] or "General")
        category = str(em["category"] or "")
        items = _itemize_for_email(subj, subject_tag, category)
        gid = db.upsert_derived_goal(
            source_type="email",
            source_id=source_id,
            title=subj,
            subject_tag=subject_tag,
            target_iso=due_date.isoformat() if due_date is not None else "",
            itemized_tasks=items,
        )
        if gid:
            counts["email"] += 1

    return counts

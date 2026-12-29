"""Smart triage classification for emails, calendar events, and Drive files."""

from __future__ import annotations

import html
import json
import re
from datetime import datetime
from email.utils import parseaddr, parsedate_to_datetime
from typing import Any
from zoneinfo import ZoneInfo

from collector.config_loader import StudioConfig, SubjectConfig

MANILA_TZ = ZoneInfo("Asia/Manila")

PROMO_SENDER_HINTS = (
    "newsletter",
    "marketing",
    "promo",
    "noreply@medium.com",
    "noreply@github.com",
    "notifications@github.com",
    "info@",
    "deals@",
    "shop@",
    "billing@",
)

URGENT_EMAIL_PATTERNS = (
    r"\blong exam\b",
    r"\ble\s*[1-6]\b",
    r"\btos\b",
    r"\btable of specifications\b",
    r"\burgent\b",
    r"\bdeadline\b",
    r"\bschedule\b",
    r"\bexam\b",
    r"\bquiz\b",
    r"\bsgd\b",
    r"\bgrades?\b",
    r"\bconsultation\b",
    r"\breminder\b",
    r"\baction required\b",
    r"\botp\b",
    r"\bverification\b",
    r"\bflight\b",
    r"\bbill\b",
    r"\bpayment\b",
)

EXAM_EVENT_PATTERNS = (
    r"\blong exam\b",
    r"\ble\s*[1-6]\b",
    r"\bquiz\b",
    r"\bcompre\b",
    r"\bfinals\b",
    r"\bmidterm\b",
    r"\bosce\b",
    r"\bpractical\b",
    r"\bexam\b",
    r"\bexamination\b",
)

CLASS_EVENT_PATTERNS = (
    r"\bsgd\b",
    r"\blecture\b",
    r"\blab\b",
    r"\btutorial\b",
    r"\bward\b",
    r"\bclinic\b",
    r"\bcase\b",
    r"\bsession\b",
    r"\bconference\b",
)

DUE_HINT_RE = re.compile(
    r"\b(Due\s+(?:today|tomorrow|yesterday|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,?\s+[A-Z][a-z]+\s+\d{1,2}|[A-Z][a-z]{2,8}\s+\d{1,2}(?:,\s*\d{4})?(?:\s+\d{1,2}:\d{2}\s*(?:AM|PM))?))",
    re.IGNORECASE,
)


NON_SUBJECT_COURSE_RE = re.compile(
    r"(\[aap\b|applied augustinian philosophy|\bintegritas\b)",
    re.IGNORECASE,
)


def _normalize_for_match(text: str) -> str:
    return re.sub(r"[_/]+", " ", text.lower())


def _word_match(term: str, normalized_text: str) -> bool:
    t = _normalize_for_match(term).strip()
    if not t:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", normalized_text))


def match_subject(
    text: str,
    subjects: list[SubjectConfig],
    fallback_subject: str = "General",
) -> str:
    """Match a piece of text against YL3 subject prefixes and keywords using word boundaries."""
    if not text:
        return fallback_subject
    norm = _normalize_for_match(text)

    if NON_SUBJECT_COURSE_RE.search(norm):
        return fallback_subject

    # Pass 1: explicit calendar prefixes (longest prefix first, strict word-boundary match)
    pref_candidates: list[tuple[int, str, str]] = []
    for subj in subjects:
        for pref in subj.calendar_prefixes:
            p = _normalize_for_match(pref).strip()
            if p:
                pref_candidates.append((len(p), p, subj.name))
                if p == "commed":
                    pref_candidates.append((len("com med"), "com med", subj.name))
    pref_candidates.sort(key=lambda x: x[0], reverse=True)
    for _, p, subj_name in pref_candidates:
        if _word_match(p, norm):
            return subj_name

    # Pass 2: subject name + keywords (word-boundary for short terms; substring ok for >=6-char terms)
    best_name = fallback_subject
    best_score = 0
    for subj in subjects:
        score = 0
        s_norm = _normalize_for_match(subj.name).strip()
        if (len(s_norm) >= 6 and s_norm in norm) or _word_match(subj.name, norm):
            score += 3
        for kw in subj.keywords:
            k_norm = _normalize_for_match(kw).strip()
            if not k_norm:
                continue
            if (len(k_norm) >= 6 and k_norm in norm) or _word_match(kw, norm):
                score += 2
        if score > best_score:
            best_score = score
            best_name = subj.name

    return best_name


def _header_map(payload: dict[str, Any]) -> dict[str, str]:
    headers = payload.get("headers", []) if isinstance(payload, dict) else []
    out: dict[str, str] = {}
    for h in headers:
        name = str(h.get("name", "")).lower()
        if name and name not in out:
            out[name] = str(h.get("value", ""))
    return out


def _parse_email_time(headers: dict[str, str], internal_ms: Any) -> tuple[str, int]:
    if internal_ms:
        try:
            ts = int(int(internal_ms) / 1000)
            return datetime.fromtimestamp(ts, MANILA_TZ).isoformat(), ts
        except Exception:
            pass
    date_hdr = headers.get("date", "")
    if date_hdr:
        try:
            dt = parsedate_to_datetime(date_hdr)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=MANILA_TZ)
            dt_m = dt.astimezone(MANILA_TZ)
            return dt_m.isoformat(), int(dt_m.timestamp())
        except Exception:
            pass
    now = datetime.now(MANILA_TZ)
    return now.isoformat(), int(now.timestamp())


def is_promotional_noise(msg: dict[str, Any], headers: dict[str, str], sender_email: str) -> bool:
    labels = set(msg.get("labelIds") or [])
    if "CATEGORY_PROMOTIONS" in labels or "CATEGORY_SOCIAL" in labels:
        return True
    low_sender = sender_email.lower()
    if "classroom.google.com" in low_sender or "chime-notifications" in low_sender:
        return False
    if "list-unsubscribe" in headers and any(h in low_sender for h in PROMO_SENDER_HINTS):
        return True
    return False


def classify_email(
    msg: dict[str, Any],
    account: str,
    account_label: str,
    config: StudioConfig,
    now_iso: str,
) -> dict[str, Any] | None:
    """Normalize and triage a Gmail API JSON message."""
    payload = msg.get("payload") or {}
    headers = _header_map(payload)
    sender_name, sender_email = parseaddr(headers.get("from", ""))
    sender_email = sender_email.lower().strip()
    sender_name = sender_name.strip() or sender_email or "Unknown Sender"

    if is_promotional_noise(msg, headers, sender_email):
        return None

    subject = html.unescape(headers.get("subject", "").strip()) or "(No subject)"
    snippet = html.unescape((msg.get("snippet") or "").strip())
    labels = list(msg.get("labelIds") or [])
    is_unread = 1 if "UNREAD" in labels else 0
    received_at, received_ts = _parse_email_time(headers, msg.get("internalDate"))

    combined = f"{subject} {snippet} {sender_name} {sender_email}"
    low_combined = combined.lower()

    is_classroom = (
        "classroom.google.com" in sender_email
        or "chime-notifications" in sender_email
        or "google classroom" in low_combined
        or "new assignment" in low_combined
        or "new announcement" in low_combined
        or "new material" in low_combined
    )
    is_prof = sender_email in config.professor_allowlist
    is_policy_notice = (
        "googleplay-noreply@google.com" in sender_email
        or "upcoming changes to" in low_combined
        or "terms of service" in low_combined
        or "privacy policy" in low_combined
    )
    has_urgent_kw = (not is_policy_notice) and any(re.search(pat, low_combined) for pat in URGENT_EMAIL_PATTERNS)

    due_match = DUE_HINT_RE.search(f"{subject} {snippet}")
    due_hint = due_match.group(1).strip() if due_match else ""

    subject_tag = match_subject(
        f"{subject} {snippet}",
        config.subjects,
        fallback_subject="General" if account_label == "lcup" else "Personal",
    )

    if is_classroom:
        category = "Classroom"
    elif is_prof or has_urgent_kw or "IMPORTANT" in labels and is_unread and account_label == "lcup":
        category = "Urgent"
    elif account_label == "lcup" or subject_tag not in ("General", "Personal"):
        category = "Med School"
    else:
        category = "Personal"

    score = 20
    if is_unread:
        score += 25
    if category == "Urgent":
        score += 30
    elif category == "Classroom":
        score += 26
    elif category == "Med School":
        score += 12
    if is_prof:
        score += 20
    if due_hint:
        score += 15
    if "STARRED" in labels:
        score += 10
    score = min(100, score)

    if score >= 65:
        priority = "high"
    elif score >= 40:
        priority = "medium"
    else:
        priority = "low"

    thread_id = str(msg.get("threadId") or msg.get("id"))
    gmail_url = f"https://mail.google.com/mail/u/?authuser={account}#inbox/{thread_id}"

    return {
        "id": str(msg["id"]),
        "account": account,
        "account_label": account_label,
        "thread_id": thread_id,
        "sender_name": sender_name,
        "sender_email": sender_email,
        "subject": subject,
        "snippet": snippet,
        "received_at": received_at,
        "received_ts": received_ts,
        "is_unread": is_unread,
        "category": category,
        "subject_tag": subject_tag,
        "priority": priority,
        "priority_score": score,
        "due_hint": due_hint,
        "gmail_url": gmail_url,
        "labels_json": json.dumps(labels),
        "raw_synced_at": now_iso,
    }


def classify_calendar_event(
    ev: dict[str, Any],
    calendar_id: str,
    calendar_name: str,
    config: StudioConfig,
    now_iso: str,
) -> dict[str, Any]:
    """Normalize and classify a Google Calendar event."""
    title = (ev.get("summary") or "(Untitled Event)").strip()
    description = (ev.get("description") or "").strip()
    location = (ev.get("location") or "").strip()

    start_obj = ev.get("start") or {}
    end_obj = ev.get("end") or {}
    is_all_day = 1 if ("date" in start_obj and "dateTime" not in start_obj) else 0

    if is_all_day:
        start_iso = f"{start_obj['date']}T00:00:00+08:00"
        end_iso = f"{end_obj.get('date', start_obj['date'])}T00:00:00+08:00"
    else:
        start_iso = str(start_obj.get("dateTime") or now_iso)
        end_iso = str(end_obj.get("dateTime") or start_iso)

    try:
        dt_start = datetime.fromisoformat(start_iso)
        if dt_start.tzinfo is None:
            dt_start = dt_start.replace(tzinfo=MANILA_TZ)
        start_ts = int(dt_start.timestamp())
    except Exception:
        start_ts = int(datetime.now(MANILA_TZ).timestamp())

    text = f"{title} {description}"
    low_title = title.lower()
    low_cal = calendar_name.lower()

    is_holiday_title = bool(re.search(r"\bholiday\b|\bno study\b", low_title))
    is_personal_routine_title = bool(re.search(r"\bgym\b|\bworkout\b|\bexercise\b|\bhaircut\b|\bcommute\b", low_title))

    if "holiday" in low_cal or "holiday" in calendar_id.lower() or is_holiday_title:
        event_type = "holiday"
        subject_tag = "General"
    elif is_personal_routine_title:
        event_type = "personal"
        subject_tag = "Personal"
    elif any(re.search(pat, low_title) for pat in EXAM_EVENT_PATTERNS):
        event_type = "exam"
        subject_tag = match_subject(title, config.subjects, fallback_subject="General")
        if subject_tag == "General":
            subject_tag = match_subject(text, config.subjects, fallback_subject="General")
    elif "family" in low_cal:
        event_type = "personal"
        subject_tag = match_subject(title, config.subjects, fallback_subject="Personal")
    elif (
        (subject_tag := match_subject(title, config.subjects, fallback_subject="General")) != "General"
        or any(re.search(pat, low_title) for pat in CLASS_EVENT_PATTERNS)
        or "yl3" in low_cal
    ):
        event_type = "class"
    else:
        event_type = "personal"
        subject_tag = "Personal"

    return {
        "id": f"{calendar_id}::{ev['id']}",
        "calendar_id": calendar_id,
        "calendar_name": calendar_name,
        "title": title,
        "description": description,
        "location": location,
        "start_iso": start_iso,
        "end_iso": end_iso,
        "start_ts": start_ts,
        "is_all_day": is_all_day,
        "event_type": event_type,
        "subject_tag": subject_tag,
        "html_link": str(ev.get("htmlLink") or ""),
        "raw_synced_at": now_iso,
    }


def classify_drive_file(
    item: dict[str, Any],
    account: str,
    account_label: str,
    source_label: str,
    folder_subject: str,
    config: StudioConfig,
    now_iso: str,
) -> dict[str, Any]:
    """Normalize and classify a Google Drive file or folder."""
    file_id = str(item["id"])
    name = str(item.get("name") or "Untitled").strip()
    mime = str(item.get("mimeType") or "")
    mod = str(item.get("modifiedTime") or item.get("createdTime") or now_iso)
    try:
        dt = datetime.fromisoformat(mod.replace("Z", "+00:00")).astimezone(MANILA_TZ)
        mod_local = dt.isoformat()
        mod_ts = int(dt.timestamp())
    except Exception:
        mod_local = now_iso
        mod_ts = int(datetime.now(MANILA_TZ).timestamp())

    low = f"{name} {source_label}".lower()
    if "tos" in low or "exam" in low or "samplex" in low or "quiz" in low:
        file_kind = "TOS / Exam"
    elif "schedule" in low or "calendar" in low:
        file_kind = "Schedule"
    elif "trans" in low or "pre-read" in low or "preread" in low or "sgd" in low:
        file_kind = "Trans"
    elif "presentation" in mime or name.lower().endswith((".ppt", ".pptx")) or "ppt" in low or "slides" in low:
        file_kind = "PPT / Slides"
    elif "book" in low or "edition" in low or "textbook" in low:
        file_kind = "Book"
    elif "studio" in low or "digest" in low:
        file_kind = "Studio PDF"
    elif mime == "application/vnd.google-apps.folder":
        file_kind = "Folder"
    else:
        file_kind = "Document"

    fallback = folder_subject if folder_subject and folder_subject != "General" else ("General" if account_label == "lcup" else "Personal")
    match_source = "" if source_label.startswith("Recent (") else source_label
    subject_tag = match_subject(f"{name} {match_source}", config.subjects, fallback_subject=fallback)

    if mime == "application/vnd.google-apps.folder":
        web_url = f"https://drive.google.com/drive/folders/{file_id}"
    else:
        web_url = f"https://drive.google.com/file/d/{file_id}/view"

    return {
        "id": file_id,
        "account": account,
        "account_label": account_label,
        "name": name,
        "mime_type": mime,
        "modified_time": mod_local,
        "modified_ts": mod_ts,
        "source_label": source_label,
        "file_kind": file_kind,
        "subject_tag": subject_tag,
        "web_url": web_url,
        "raw_synced_at": now_iso,
    }
